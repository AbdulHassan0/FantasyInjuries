import json, os, urllib.request, urllib.parse, gzip, csv, io, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).parent
PORT=int(os.environ.get("PORT","10000"))
CACHE=ROOT/".cache"; CACHE.mkdir(exist_ok=True)

def get_json(url):
    req=urllib.request.Request(url,headers={"User-Agent":"FantasyInjuries/1.0"})
    with urllib.request.urlopen(req,timeout=30) as r: return json.loads(r.read())
def get_text(url):
    req=urllib.request.Request(url,headers={"User-Agent":"FantasyInjuries/1.0"})
    with urllib.request.urlopen(req,timeout=60) as r: return r.read()
def cached(key,url,ttl=14400):
    p=CACHE/key
    if p.exists() and time.time()-p.stat().st_mtime<ttl: return p.read_bytes()
    b=get_text(url); p.write_bytes(b); return b
def csv_rows(raw, zipped=False):
    if zipped: raw=gzip.decompress(raw)
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
def sleeper_user(identifier):
    if identifier.isdigit(): return None
    return get_json("https://api.sleeper.app/v1/user/"+urllib.parse.quote(identifier))
def leagues(uid,season):
    return get_json(f"https://api.sleeper.app/v1/user/{uid}/leagues/nfl/{season}")
def analyze(identifier,season,league_id=None):
    user=sleeper_user(identifier)
    uid=(user or {}).get("user_id") if user else identifier
    if not uid: raise ValueError("Sleeper username not found.")
    ls=leagues(uid,season)
    if league_id: ls=[x for x in ls if str(x.get("league_id"))==str(league_id)]
    if not ls: raise ValueError("No Sleeper leagues found for that user and season.")
    injury=csv_rows(cached(f"injuries_{season}.csv",f"https://github.com/nflverse/nflverse-data/releases/download/injuries/injuries_{season}.csv"))
    stats=csv_rows(cached(f"stats_{season}.csv.gz",f"https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{season}.csv.gz"),True)
    cross=csv_rows(cached("players.csv","https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv",604800))
    def first(d,*keys):
        for k in keys:
            if d.get(k): return str(d[k])
        return ""
    idmap={}
    for p in cross:
        pid=first(p,"gsis_id","gsis","gsis_id")
        sid=first(p,"sleeper_id")
        if pid and sid: idmap[sid]=pid
    stats_by={}
    for s in stats:
        pid=first(s,"player_id","gsis_id")
        try: wk=int(s.get("week") or 0); pts=float(s.get("fantasy_points_ppr") or 0)
        except: continue
        stats_by.setdefault((pid,wk),pts)
    inj_by={}
    for x in injury:
        pid=first(x,"gsis_id","player_id")
        wk=first(x,"week")
        status=(first(x,"report_status","practice_status","status")).lower()
        try: wk=int(wk)
        except: continue
        if status in ("out","ir","injured reserve","pup","nfi") or "injured reserve" in status:
            inj_by.setdefault((pid,wk),True)
    results=[]
    for lg in ls:
        rosters=get_json(f"https://api.sleeper.app/v1/league/{lg['league_id']}/rosters")
        users=get_json(f"https://api.sleeper.app/v1/league/{lg['league_id']}/users")
        names={u.get("user_id"):u.get("display_name") or u.get("username") or "Team" for u in users}
        weeks=[]
        for wk in range(1,19):
            try: weeks.append((wk,get_json(f"https://api.sleeper.app/v1/league/{lg['league_id']}/matchups/{wk}")))
            except: pass
        teamrows=[]
        for roster in rosters:
            rid=roster.get("roster_id"); owner=roster.get("owner_id")
            players=roster.get("players") or []
            total=injured=lost=injweeks=0
            detail=[]
            for sid in players:
                pid=idmap.get(str(sid))
                if not pid: continue
                player_name=str(sid)
                for w,matchups in weeks:
                    unavailable=inj_by.get((pid,w),False)
                    pts=stats_by.get((pid,w))
                    if pts is not None: total+=pts
                    if unavailable:
                        injured+=1; injweeks+=1
                        if pts is not None: lost+=max(0,pts)
                if injured: detail.append({"player_id":sid,"weeks_out":injured})
                injured=0
            roster_count=len(players)
            rate=(injweeks/(max(1,roster_count)*max(1,len(weeks))))*100
            teamrows.append({"team":names.get(owner,"Team "+str(rid)),"roster_size":roster_count,"injury_weeks":injweeks,"injury_rate":round(rate,1),"points_unavailable":round(lost,1)})
        maxv=max([x["injury_rate"] for x in teamrows] or [1])
        for x in teamrows: x["burden_score"]=round(x["injury_rate"]/maxv*100,1) if maxv else 0
        teamrows.sort(key=lambda x:x["burden_score"],reverse=True)
        results.append({"league":lg.get("name") or "Sleeper League","league_id":lg["league_id"],"teams":teamrows})
    return {"season":season,"leagues":results,"methodology":"Confirmed Out/IR/PUP/NFI player-weeks are counted when matched to nflverse injury data. Points unavailable is a proxy based on player fantasy points in unavailable weeks; missing player-ID matches are excluded. Scores are relative within each league."}

class Handler(BaseHTTPRequestHandler):
    def send(self,status,body,ctype="application/json"):
        b=body if isinstance(body,bytes) else body.encode()
        self.send_response(status); self.send_header("Content-Type",ctype); self.send_header("Content-Length",str(len(b))); self.send_header("Access-Control-Allow-Origin","*"); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self):
        self.send_response(204); self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Access-Control-Allow-Headers","Content-Type"); self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS"); self.end_headers()
    def do_GET(self):
        route=urllib.parse.urlparse(self.path)
        path=route.path
        if path=="/api/health": return self.send(200,json.dumps({"ok":True}))
        if path=="/": return self.send(200,(ROOT/"index.html").read_bytes(),"text/html; charset=utf-8")
        if path=="/api/connect":
            q=urllib.parse.parse_qs(route.query); ident=q.get("identifier",[""])[0]; season=q.get("season",["2026"])[0]
            try:
                u=sleeper_user(ident); uid=(u or {}).get("user_id") if u else ident
                if not uid: raise ValueError("Sleeper user not found.")
                return self.send(200,json.dumps({"leagues":leagues(uid,season)}))
            except Exception as e: return self.send(400,json.dumps({"error":str(e)}))
        return self.send(404,json.dumps({"error":"Not found"}))
    def do_POST(self):
        if self.path!="/api/analyze": return self.send(404,json.dumps({"error":"Not found"}))
        try:
            data=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))))
            result=analyze(str(data["identifier"]),str(data["season"]),data.get("league_id"))
            self.send(200,json.dumps(result))
        except Exception as e: self.send(400,json.dumps({"error":str(e)}))
    def log_message(self,*a): pass

if __name__=="__main__":
    ThreadingHTTPServer(("0.0.0.0",PORT),Handler).serve_forever()
