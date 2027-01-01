#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 config.json 参数化找岗扫描：职位页→搜索框→滚轮加载→读 JD→初筛→输出候选。

用法: python feed_scan.py --config config.json "关键词" [滚动次数] [读JD张数]
所有城市、分类底薪门槛、优先类目、黑名单、排除项均从 config 读取，不写死在脚本里。
"""
import os, sys, json, time, re, argparse, urllib.request, websocket

for k in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'ALL_PROXY', 'all_proxy']:
    os.environ.pop(k, None)
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))

COLLECT = """(()=>{return [...document.querySelectorAll('.job-card-box')].map(function(c,i){
  var t=(c.innerText||'').replace(/\\s+/g,' ').trim();
  var a=c.querySelector('a'); var mm=(a?a.href:'').match(/job_detail\\/([^.?]+)/);
  return {i:i, jid:mm?mm[1]:'', raw:t.slice(0,180)};
})})()"""


def load_cfg(path):
    with open(path, 'r', encoding='utf-8-sig') as f:
        return json.load(f)


def floor_for(cfg, text):
    """按岗位类型匹配分类底薪门槛（K），返回该岗适用的最低底薪。"""
    sal = cfg['candidate']['salary']
    if sal.get('mode') == 'by_job_type':
        for rule in sal.get('by_job_type', []):
            if any(k in text for k in rule.get('match', [])):
                return float(rule['floor_k']), rule.get('exception', False)
    return float(sal.get('default_floor_k', 15)), False


class J:
    def __init__(self, port):
        pages = json.loads(DIRECT.open('http://127.0.0.1:%d/json/list' % port, timeout=10).read().decode('utf-8', 'replace'))
        p = next((x for x in pages if x.get('type') == 'page' and '/web/geek/' in x.get('url', '')), None)
        if p is None:
            p = next((x for x in pages if x.get('type') == 'page' and 'zhipin' in x.get('url', '')), None)
        if p is None:
            raise RuntimeError('no zhipin page found; check login & CDP')
        self.ws = websocket.create_connection(p['webSocketDebuggerUrl'], timeout=25, suppress_origin=True)
        self.mid = 31000

    def ev(self, e):
        self.mid += 1
        self.ws.send(json.dumps({'id': self.mid, 'method': 'Runtime.evaluate',
                                 'params': {'expression': e, 'returnByValue': True}}, ensure_ascii=False))
        while True:
            r = json.loads(self.ws.recv())
            if r.get('id') == self.mid:
                return r.get('result', {}).get('result', {}).get('value')

    def nav(self, url, wait=3.0):
        self.mid += 1
        self.ws.send(json.dumps({'id': self.mid, 'method': 'Page.navigate', 'params': {'url': url}}, ensure_ascii=False))
        while True:
            r = json.loads(self.ws.recv())
            if r.get('id') == self.mid:
                break
        for _ in range(16):
            time.sleep(wait / 4)
            if (self.ev("document.querySelectorAll('.job-card-box').length") or 0) > 2:
                return True
        return False

    def click(self, x, y):
        for t in ['mouseMoved', 'mousePressed', 'mouseReleased']:
            par = {'type': t, 'x': x, 'y': y}
            if t != 'mouseMoved':
                par.update({'button': 'left', 'clickCount': 1})
            self.mid += 1
            self.ws.send(json.dumps({'id': self.mid, 'method': 'Input.dispatchMouseEvent', 'params': par}, ensure_ascii=False))
            while True:
                r = json.loads(self.ws.recv())
                if r.get('id') == self.mid:
                    break
            time.sleep(0.12)

    def key(self, key, code, vk, modifiers=0):
        for typ in ['keyDown', 'keyUp']:
            self.mid += 1
            par = {'type': typ, 'key': key, 'code': code, 'windowsVirtualKeyCode': vk,
                   'nativeVirtualKeyCode': vk, 'modifiers': modifiers}
            self.ws.send(json.dumps({'id': self.mid, 'method': 'Input.dispatchKeyEvent', 'params': par}, ensure_ascii=False))
            while True:
                r = json.loads(self.ws.recv())
                if r.get('id') == self.mid:
                    break
            time.sleep(0.08)

    def insert(self, text):
        self.mid += 1
        self.ws.send(json.dumps({'id': self.mid, 'method': 'Input.insertText', 'params': {'text': text}}, ensure_ascii=False))
        while True:
            r = json.loads(self.ws.recv())
            if r.get('id') == self.mid:
                return

    def search_box(self, kw):
        pos = self.ev("""(()=>{var i=[...document.querySelectorAll('input')].filter(function(x){return (x.placeholder||'').indexOf('搜索职位')>=0&&x.getBoundingClientRect().width>60})[0];if(!i)return null;var q=i.getBoundingClientRect();return {x:Math.round(q.x+q.width/2),y:Math.round(q.y+q.height/2)}})()""")
        bpos = self.ev("""(()=>{var b=document.querySelector('.search-btn');if(!b)return null;var q=b.getBoundingClientRect();return {x:Math.round(q.x+q.width/2),y:Math.round(q.y+q.height/2)}})()""")
        if not pos or not bpos:
            return False
        self.click(pos['x'], pos['y']); time.sleep(0.4)
        self.key('a', 'KeyA', 65, modifiers=2)
        self.key('Backspace', 'Backspace', 8); time.sleep(0.2)
        self.insert(kw); time.sleep(0.5)
        self.click(bpos['x'], bpos['y'])
        for _ in range(14):
            time.sleep(1.0)
            if (self.ev("document.querySelectorAll('.job-card-box').length") or 0) > 2:
                return True
        return False

    def close(self):
        self.ws.close()


def cat_of(text, priority):
    for name, kws in priority:
        if any(k in text for k in kws):
            return name
    return '其他'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default='config.json')
    ap.add_argument('kw', nargs='?', default='电商运营')
    ap.add_argument('scrolls', nargs='?', type=int, default=4)
    ap.add_argument('jd_n', nargs='?', type=int, default=6)
    a = ap.parse_args()
    cfg = load_cfg(a.config)
    city = cfg['candidate']['city']
    blacklist = cfg['filters'].get('blacklist', [])
    abandoned = cfg['filters'].get('abandoned', [])
    excluded_nature = cfg['filters'].get('excluded_nature', [])
    excluded_tracks = cfg['filters'].get('excluded_tracks', [])
    priority = cfg['candidate'].get('priority_categories', [])
    priority_kw = cfg.get('category_keywords', {})

    js = J(cfg['runtime'].get('cdp_port', 9222))
    ok = js.nav('https://www.zhipin.com/web/geek/jobs')
    print('[①职位页] 加载=%s cards=%s (目标城市=%s)' % (ok, js.ev("document.querySelectorAll('.job-card-box').length"), city))
    sok = js.search_box(a.kw)
    print('[②搜索框] kw=%s 生效=%s' % (a.kw, sok))

    last = 0
    for k in range(a.scrolls):
        js.ev('window.scrollBy(0,900)')
        time.sleep(1.5)
        n = js.ev("document.querySelectorAll('.job-card-box').length") or 0
        print('  滚%ds -> cards=%s' % (k + 1, n))
        if n == last:
            break
        last = n
    cards = js.ev(COLLECT) or []
    seen, uni = set(), []
    for c in cards:
        if c['jid'] and c['jid'] not in seen:
            seen.add(c['jid']); uni.append(c)
    print('[收集] 去重后 %d 条' % len(uni))

    cand, stats = [], {}
    for c in uni:
        r = c['raw']
        floor, is_exc = floor_for(cfg, r)
        if any(b in r for b in blacklist + abandoned):
            stats['黑名单/已放弃'] = stats.get('黑名单/已放弃', 0) + 1; continue
        if any(x in r for x in excluded_nature):
            stats['岗位性质排除'] = stats.get('岗位性质排除', 0) + 1; continue
        if any(x in r for x in excluded_tracks):
            stats['排除赛道'] = stats.get('排除赛道', 0) + 1; continue
        if city not in r:
            stats['非目标城市'] = stats.get('非目标城市', 0) + 1; continue
        if any(l in r for l in ['无底薪', '纯提成', '没有底薪', '礼物打赏', '礼物提成']):
            stats['三不投/打赏'] = stats.get('三不投/打赏', 0) + 1; continue
        mb = re.search(r'底薪\s*(\d+(?:\.\d+)?)\s*[kK千]', r)
        if mb and float(mb.group(1)) < floor:
            stats['低于分类底薪门槛'] = stats.get('低于分类底薪门槛', 0) + 1; continue
        pk = priority_kw or {name: [name] for name in priority}
        cat = next((n for n, kws in pk.items() if any(k in r for k in kws)), '其他')
        cand.append({'jid': c['jid'], 'raw': r, 'cat': cat, 'floor_k': floor, 'is_exception': is_exc})
    cand.sort(key=lambda x: 0 if x['cat'] != '其他' else 1)
    print('[初筛] %d 条候选；排除统计=%s' % (len(cand), json.dumps(stats, ensure_ascii=False)))

    for x in cand[:a.jd_n]:
        idx = next(c['i'] for c in cards if c['jid'] == x['jid'])
        js.ev("(()=>{var c=document.querySelectorAll('.job-card-box')[%d];var a=c.querySelector('a');a.scrollIntoView({block:'center'});a.click();return 1})()" % idx)
        time.sleep(1.8)
        jd = js.ev("""(()=>{var out=[];[...document.querySelectorAll('[class*=job-detail]')].forEach(function(d){var t=(d.innerText||'').replace(/\\s+/g,' ');if(t.length>120)out.push(t)});if(!out.length)return '';return out.sort(function(a,b){return b.length-a.length})[0].slice(0,1200)})()""") or ''
        x['jd'] = jd
        print('   JD[%s] len=%d | %s' % (x['cat'], len(jd), jd[:80]))
        time.sleep(0.6)

    out = 'feed_%s.json' % time.strftime('%H%M%S')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'kw': a.kw, 'city': city, 'stats': stats, 'cands': cand}, f, ensure_ascii=False, indent=1)
    print('[输出]', out)
    js.close()


if __name__ == '__main__':
    main()
