import csv, gzip, io, json, os, time, urllib.parse, urllib.request
from collections import defaultdict, deque
from threading import Lock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).parent
PORT=int(os.environ.get("PORT","10000"))
CACHE=Path(os.environ.get("DATA_DIR",str(ROOT/".cache"))).expanduser(); CACHE.mkdir(parents=True,exist_ok=True)
TIMEOUT=45
RATE_WINDOW=60
RATE_LIMIT=12
RATE_BUCKETS=defaultdict(deque)
RATE_LOCK=Lock()

def fetch(url, timeout=TIMEOUT):
    req=urllib.request.Request(url,headers={"User-Agent":"FantasyInjuryReport/2.0 (research dashboard)"})
    with urllib.request.urlopen(req,timeout=timeout) as r: return r.read()
def json_get(url): return json.loads(fetch(url))
def cached(key,url,ttl=14400):
    p=CACHE/key
    if p.exists() and time.time()-p.stat().st_mtime<ttl: return p.read_bytes()
    raw=fetch(url); p.write_bytes(raw); return raw
def read_csv(raw, zipped=False):
    if zipped: raw=gzip.decompress(raw)
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
def num(d,*keys):
    for k in keys:
        try:
            v=d.get(k)
            if v not in (None,""): return float(v)
        except (TypeError,ValueError): pass
    return 0.0
def text(d,*keys):
    for k in keys:
        v=d.get(k)
        if v not in (None,""): return str(v).strip()
    return ""
def sleeper_user(identifier):
    if identifier.isdigit(): return {"user_id":identifier}
    u=json_get("https://api.sleeper.app/v1/user/"+urllib.parse.quote(identifier))
    if not u: raise ValueError("Sleeper username not found.")
    return u
def get_leagues(uid,season):
    return json_get(f"https://api.sleeper.app/v1/user/{uid}/leagues/nfl/{season}") or []
def points_for(stats, scoring):
    # Sleeper scoring keys; unsupported bonuses are surfaced in the report.
    s=scoring or {}
    def val(key, default): return float(s.get(key,default))
    p=0.0
    p+=num(stats,"passing_yards")*val("pass_yd",0.04)
    p+=num(stats,"passing_tds")*val("pass_td",4)
    p+=num(stats,"interceptions")*val("pass_int",-2)
    p+=num(stats,"passing_2pt_conversions")*val("pass_2pt",2)
    p+=num(stats,"sacks_suffered")*val("pass_sack",0)
    p+=num(stats,"rushing_yards")*val("rush_yd",0.1)
    p+=num(stats,"rushing_tds")*val("rush_td",6)
    p+=num(stats,"rushing_2pt_conversions")*val("rush_2pt",2)
    p+=num(stats,"receptions")*val("rec",1)
    p+=num(stats,"receiving_yards")*val("rec_yd",0.1)
    p+=num(stats,"receiving_tds")*val("rec_td",6)
    p+=num(stats,"receiving_2pt_conversions")*val("rec_2pt",2)
    fumbles=num(stats,"sack_fumbles_lost")+num(stats,"rushing_fumbles_lost")+num(stats,"receiving_fumbles_lost")
    if not fumbles: fumbles=num(stats,"fumbles_lost")
    p+=fumbles*val("fum_lost",-2)
    # Kicker scoring, where present.
    for bucket,default in [("fgm_0_19",3),("fgm_20_29",3),("fgm_30_39",3),("fgm_40_49",4),("fgm_50_plus",5)]:
        p+=num(stats,bucket)*val(bucket,default)
    p+=num(stats,"pat_made")*val("xpm",1)
    p+=num(stats,"pat_missed")*val("xpmiss",0)
    return round(p,3)
def position_key(p):
    p=(p or "").upper()
    if p in ("QB","RB","WR","TE","K","DEF","DST"): return "DST" if p=="DEF" else p
    return "OTHER"
def percentile(values, value):
    if not values: return 0.0
    less=sum(1 for x in values if x<value); equal=sum(1 for x in values if x==value)
    return round(100*(less+0.5*equal)/len(values),1)

def analyze(identifier,season,selected_league=None,through_week=None):
    user=sleeper_user(identifier); uid=user["user_id"]
    leagues=get_leagues(uid,season)
    if selected_league: leagues=[x for x in leagues if str(x.get("league_id"))==str(selected_league)]
    if not leagues: raise ValueError(f"No Sleeper leagues found for this user in {season}. Check the username, season, and league privacy.")
    injury_rows=read_csv(cached(f"injuries_{season}.csv",f"https://github.com/nflverse/nflverse-data/releases/download/injuries/injuries_{season}.csv"))
    stat_rows=read_csv(cached(f"stats_{season}.csv.gz",f"https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{season}.csv.gz"),True)
    cross_rows=read_csv(cached("player_crosswalk.csv","https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv",604800))
    sleeper_to_gsis={}; sleeper_to_name={}; sleeper_to_pos={}
    for p in cross_rows:
        sid=text(p,"sleeper_id"); gid=text(p,"gsis_id","gsis")
        if sid and gid:
            sleeper_to_gsis[sid]=gid
            sleeper_to_name[sid]=text(p,"full_name","name") or sid
            sleeper_to_pos[sid]=position_key(text(p,"position"))
    stat_by=defaultdict(dict); stat_pos={}
    for row in stat_rows:
        pid=text(row,"player_id","gsis_id"); wk=int(num(row,"week"))
        if not pid or not wk: continue
        stat_by[pid][wk]=row
        stat_pos[pid]=position_key(text(row,"position"))
    injury_by=defaultdict(list)
    for row in injury_rows:
        pid=text(row,"gsis_id","player_id"); wk=int(num(row,"week"))
        status=text(row,"report_status","status").lower()
        if pid and wk and status:
            injury_by[(pid,wk)].append({"status":status,"injury":text(row,"report_primary_injury","practice_primary_injury")})
    outputs=[]
    for league in leagues:
        lid=league["league_id"]; scoring=league.get("scoring_settings") or {}
        settings=league.get("settings") or {}
        roster_positions=league.get("roster_positions") or []
        users=json_get(f"https://api.sleeper.app/v1/league/{lid}/users") or []
        # Matchup objects identify rosters, not their owners. Resolve the
        # roster_id -> owner_id relation from Sleeper's rosters endpoint.
        rosters=json_get(f"https://api.sleeper.app/v1/league/{lid}/rosters") or []
        users_by_id={str(u.get("user_id")):u for u in users}
        roster_info={str(r.get("roster_id")):r for r in rosters}
        def team_owner(roster_id):
            roster=roster_info.get(str(roster_id),{})
            owner_id=str(roster.get("owner_id") or "")
            user_obj=users_by_id.get(owner_id,{})
            return text(user_obj,"display_name","username") or ""
        def team_label(roster_id):
            roster=roster_info.get(str(roster_id),{})
            owner_id=str(roster.get("owner_id") or "")
            user_obj=users_by_id.get(owner_id,{})
            roster_meta=roster.get("metadata") or {}
            user_meta=user_obj.get("metadata") or {}
            return (text(roster_meta,"team_name","name")
                    or text(user_meta,"team_name")
                    or text(user_obj,"display_name","username")
                    or f"Team {roster_id}")
        matchups_by_week={}
        max_week=int(through_week or 18)
        for wk in range(1,max_week+1):
            try:
                data=json_get(f"https://api.sleeper.app/v1/league/{lid}/matchups/{wk}") or []
                if data: matchups_by_week[wk]=data
            except Exception: continue
        if not matchups_by_week: raise ValueError("Sleeper returned no weekly matchup/roster history for this league and season.")
        # Replacement level is the first player outside the league-wide starter pool,
        # not the third-best NFL player. Flex demand is allocated approximately.
        slot_counts=defaultdict(int); flex_slots=0; rec_flex_slots=0; super_flex_slots=0
        for slot0 in roster_positions:
            slot=str(slot0).upper()
            if slot in ("QB","RB","WR","TE","K","DEF","DST"):
                slot_counts[position_key(slot)]+=1
            elif slot=="FLEX": flex_slots+=1
            elif slot in ("REC_FLEX","WRRB_FLEX"): rec_flex_slots+=1
            elif slot=="SUPER_FLEX": super_flex_slots+=1
        team_count=max(1,len(users))
        flex_share={"RB":0.50,"WR":0.40,"TE":0.10}
        replacement_ranks={}
        for pos in ("QB","RB","WR","TE","K","DST"):
            extra=flex_slots*flex_share.get(pos,0.0)+rec_flex_slots*({"WR":0.65,"TE":0.35}.get(pos,0.0))+super_flex_slots*({"QB":0.50,"RB":0.20,"WR":0.20,"TE":0.10}.get(pos,0.0))
            replacement_ranks[pos]=max(0,int(round(team_count*(slot_counts.get(pos,0)+extra))))
        replacement_by_week={}
        for wk in matchups_by_week:
            pos_scores=defaultdict(list)
            for pid,weeks in stat_by.items():
                row=weeks.get(wk)
                if row:
                    pos=stat_pos.get(pid,"OTHER")
                    if pos in ("QB","RB","WR","TE","K","DST"):
                        pos_scores[pos].append(points_for(row,scoring))
            replacement_by_week[wk]={}
            for pos,vals in pos_scores.items():
                vals.sort(reverse=True)
                rank=replacement_ranks.get(pos,team_count)
                replacement_by_week[wk][pos]=vals[min(rank,len(vals)-1)] if vals else 0.0
        team=defaultdict(lambda:{"team":"","roster_weeks":0,"injury_player_weeks":0,"unique_players":set(),"injured_players":set(),"expected_lost":0.0,"vor_lost":0.0,"starter_caliber_games":0,"confirmed_out_games":0,"detail":defaultdict(lambda:{"name":"","position":"?","games_out":0,"expected_points_lost":0.0,"vor_lost":0.0,"statuses":set()})})
        week_summaries=[]
        for wk,matchups in sorted(matchups_by_week.items()):
            for m in matchups:
                rid=str(m.get("roster_id")); bucket=team[rid]
                bucket["team"]=team_label(rid)
                player_ids=m.get("players") or []
                starters=set(str(x) for x in (m.get("starters") or []) if x and str(x)!="0")
                bucket["roster_weeks"]+=len(player_ids)
                for sid0 in player_ids:
                    sid=str(sid0); bucket["unique_players"].add(sid)
                    gid=sleeper_to_gsis.get(sid)
                    if not gid: continue
                    reports=injury_by.get((gid,wk),[])
                    confirmed=[x for x in reports if x["status"] in ("out","ir","injured reserve","pup","nfi") or "injured reserve" in x["status"]]
                    if not confirmed: continue
                    # A confirmed absence is charged only if the player was on that team's roster that week.
                    bucket["injury_player_weeks"]+=1; bucket["confirmed_out_games"]+=1; bucket["injured_players"].add(sid)
                    name=sleeper_to_name.get(sid,sid); pos=sleeper_to_pos.get(sid) or stat_pos.get(gid,"OTHER")
                    history=[]
                    for prior_wk in range(1,wk):
                        row=stat_by.get(gid,{}).get(prior_wk)
                        if row:
                            val=points_for(row,scoring)
                            # Exclude DNP/bye-like zeroes; retain genuine zero-point appearances only if participation is known.
                            if num(row,"offense_snaps","special_teams_snaps","defense_snaps")>0 or val>0: history.append(val)
                    if not history:
                        continue
                    expected=sum(history[-4:])/len(history[-4:])
                    repl=replacement_by_week.get(wk,{}).get(pos,0.0)
                    vor=max(0.0,expected-repl)
                    bucket["expected_lost"]+=expected; bucket["vor_lost"]+=vor
                    if expected>repl: bucket["starter_caliber_games"]+=1
                    d=bucket["detail"][sid]; d["name"]=name; d["position"]=pos; d["games_out"]+=1; d["expected_points_lost"]+=expected; d["vor_lost"]+=vor
                    for x in confirmed: d["statuses"].add(x["status"])
            # week-level output for chart/trend
            week_summaries.append({"week":wk,"league_games":len(matchups)//2})
        rows=[]
        for rid,b in team.items():
            roster_weeks=max(1,b["roster_weeks"])
            rate=100*b["injury_player_weeks"]/roster_weeks
            unique_rate=100*len(b["injured_players"])/max(1,len(b["unique_players"]))
            rows.append({"roster_id":rid,"team":b["team"],"manager":team_owner(rid),"roster_player_weeks":b["roster_weeks"],"unique_rostered_players":len(b["unique_players"]),"unique_injured_players":len(b["injured_players"]),"injury_player_weeks":b["injury_player_weeks"],"injury_rate":round(rate,2),"unique_injury_rate":round(unique_rate,2),"confirmed_out_games":b["confirmed_out_games"],"starter_caliber_games_lost":b["starter_caliber_games"],"expected_fantasy_points_lost":round(b["expected_lost"],2),"value_above_replacement_lost":round(b["vor_lost"],2),"players":[{"player":d["name"],"position":d["position"],"games_out":d["games_out"],"expected_points_lost":round(d["expected_points_lost"],2),"vor_lost":round(d["vor_lost"],2),"statuses":sorted(d["statuses"])} for d in b["detail"].values()]})
        # Composite rank: transparent equal-weight league percentiles, not max-normalized scores.
        metric_keys=["injury_rate","value_above_replacement_lost","starter_caliber_games_lost","confirmed_out_games"]
        for key in metric_keys:
            vals=[r[key] for r in rows]
            for r in rows: r[key+"_percentile"]=percentile(vals,r[key])
        for r in rows:
            r["injury_burden_score"]=round(sum(r[k+"_percentile"] for k in metric_keys)/len(metric_keys),1)
        rows.sort(key=lambda r:(r["value_above_replacement_lost"],r["injury_burden_score"]),reverse=True)
        for i,r in enumerate(rows,1): r["rank_by_vor"]=i
        rows.sort(key=lambda r:r["injury_burden_score"],reverse=True)
        # league scoring label and caveats
        unsupported=[]
        for k in scoring:
            if k not in {"pass_yd","pass_td","pass_int","pass_2pt","pass_sack","rush_yd","rush_td","rush_2pt","rec","rec_yd","rec_td","rec_2pt","fum_lost","fgm_0_19","fgm_20_29","fgm_30_39","fgm_40_49","fgm_50_plus","xpm","xpmiss"}:
                unsupported.append(k)
        mapped=sum(1 for x in sleeper_to_gsis if x)
        outputs.append({"league":league.get("name") or "Sleeper League","league_id":lid,"season":season,"weeks_analyzed":sorted(matchups_by_week),"teams":rows,"replacement_method":"Replacement baseline is the first player outside the league-wide starter pool (teams × positional starters), with flex slots allocated approximately across eligible positions. VOR lost = max(expected injured-player points − replacement baseline, 0). Expected points use the player's previous up to four scoring appearances before the missed week.","scoring_method":"Sleeper scoring settings applied to nflverse weekly player statistics for supported offensive and kicker categories. Defensive scoring and unusual custom bonuses may be incomplete.","unsupported_scoring_settings":unsupported,"roster_history_note":"Weekly player lists from Sleeper matchup history are used to attribute each injury week to the team that rostered the player that week.","player_id_coverage_note":"Sleeper-to-GSIS crosswalk used; unmatched player IDs are excluded from injury-value calculations."})
    return {"season":season,"leagues":outputs,"source_status":{"injuries":"nflverse weekly injury reports","stats":"nflverse weekly player statistics","ownership":"Sleeper weekly matchup roster history"}}

class Handler(BaseHTTPRequestHandler):
    def send(self,status,body,ctype="application/json"):
        b=body if isinstance(body,bytes) else body.encode()
        self.send_response(status)
        self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","strict-origin-when-cross-origin")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Permissions-Policy","camera=(), microphone=(), geolocation=()")
        self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(b)
    def rate_allowed(self):
        ip=self.client_address[0] if self.client_address else "unknown"
        now=time.time()
        with RATE_LOCK:
            bucket=RATE_BUCKETS[ip]
            while bucket and now-bucket[0]>RATE_WINDOW: bucket.popleft()
            if len(bucket)>=RATE_LIMIT: return False
            bucket.append(now)
            if len(RATE_BUCKETS)>5000:
                for key in list(RATE_BUCKETS)[:1000]:
                    if key!=ip and (not RATE_BUCKETS[key] or now-RATE_BUCKETS[key][-1]>RATE_WINDOW):
                        RATE_BUCKETS.pop(key,None)
        return True
    def do_OPTIONS(self):
        self.send_response(204); self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Access-Control-Allow-Headers","Content-Type"); self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS"); self.end_headers()
    def do_GET(self):
        route=urllib.parse.urlparse(self.path); path=route.path
        if path=="/api/health": return self.send(200,json.dumps({"ok":True}))
        if path=="/": return self.send(200,(ROOT/"index.html").read_bytes(),"text/html; charset=utf-8")
        if path=="/api/connect":
            if not self.rate_allowed(): return self.send(429,json.dumps({"error":"Too many requests from this connection. Please wait one minute and try again."}))
            q=urllib.parse.parse_qs(route.query); ident=q.get("identifier",[""])[0]; season=q.get("season",["2026"])[0]
            try:
                u=sleeper_user(ident); return self.send(200,json.dumps({"leagues":get_leagues(u["user_id"],season)}))
            except Exception as e: return self.send(400,json.dumps({"error":str(e)}))
        return self.send(404,json.dumps({"error":"Not found"}))
    def do_POST(self):
        if urllib.parse.urlparse(self.path).path!="/api/analyze": return self.send(404,json.dumps({"error":"Not found"}))
        if not self.rate_allowed(): return self.send(429,json.dumps({"error":"Too many analyses from this connection. Please wait one minute and try again."}))
        try:
            length=int(self.headers.get("Content-Length",0))
            if length<1 or length>8192: return self.send(413,json.dumps({"error":"Invalid request size."}))
            data=json.loads(self.rfile.read(length))
            identifier=str(data.get("identifier","")).strip()
            season=str(data.get("season",""))
            if not identifier or len(identifier)>80 or not all(ch.isalnum() or ch in "_.-" for ch in identifier):
                return self.send(400,json.dumps({"error":"Enter a valid Sleeper username or user ID."}))
            if season not in {"2022","2023","2024","2025","2026"}:
                return self.send(400,json.dumps({"error":"Choose a supported NFL season."}))
            result=analyze(identifier,season,data.get("league_id"),data.get("through_week"))
            return self.send(200,json.dumps(result))
        except json.JSONDecodeError: return self.send(400,json.dumps({"error":"The request was not valid JSON."}))
        except Exception as e: return self.send(400,json.dumps({"error":str(e)}))
    def log_message(self,*args): pass

if __name__=="__main__":
    ThreadingHTTPServer(("0.0.0.0",PORT),Handler).serve_forever()
