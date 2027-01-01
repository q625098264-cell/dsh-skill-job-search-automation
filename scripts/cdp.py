#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CDP 控制器（参数化版）：绕过本地代理直连 Chrome 调试端口，执行页面读取/点击/输入/发送/截图。

用法:
  python cdp.py --port 9222 eval "document.title"
  python cdp.py --port 9222 send "你好，方便聊聊吗？"
  python cdp.py --port 9222 text ".user-info-wrap"
"""
import os, sys, json, time, base64, argparse, urllib.request, urllib.parse
import websocket

for k in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'ALL_PROXY', 'all_proxy']:
    os.environ.pop(k, None)
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def rpc(ws, mid, method, params=None):
    msg = {'id': mid, 'method': method}
    if params is not None:
        msg['params'] = params
    ws.send(json.dumps(msg, ensure_ascii=False))
    while True:
        data = json.loads(ws.recv())
        if data.get('id') == mid:
            return data


def get_pages(port):
    return json.loads(DIRECT.open('http://127.0.0.1:%d/json/list' % port, timeout=10).read().decode('utf-8', 'replace'))


def find_page(port, keyword='zhipin.com'):
    pages = get_pages(port)
    cands = [p for p in pages if p.get('type') == 'page' and keyword in p.get('url', '')]
    return cands[0] if cands else None


def connect(page, timeout=20):
    return websocket.create_connection(page['webSocketDebuggerUrl'], timeout=timeout, suppress_origin=True)


def ev(ws, expr, mid=1):
    r = rpc(ws, mid, 'Runtime.evaluate', {
        'expression': expr, 'returnByValue': True, 'awaitPromise': True, 'userGesture': True})
    res = r.get('result', {})
    if 'exceptionDetails' in res:
        return {'__error__': str(res['exceptionDetails'])}
    return res.get('result', {}).get('value')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=9222)
    ap.add_argument('--keyword', default='zhipin.com')
    ap.add_argument('cmd', nargs='?', default='text')
    ap.add_argument('args', nargs='*')
    a = ap.parse_args()
    page = find_page(a.port, a.keyword)
    if not page:
        print(json.dumps({'error': 'no matching page found'}, ensure_ascii=False))
        return
    ws = connect(page)
    try:
        cmd, args = a.cmd, a.args
        if cmd == 'url':
            print(ev(ws, 'location.href', 1))
        elif cmd == 'title':
            print(ev(ws, 'document.title', 1))
        elif cmd == 'text':
            sel = args[0] if args else 'body'
            print(ev(ws, '(document.querySelector(%s)||document.body).innerText' % json.dumps(sel), 1))
        elif cmd == 'html':
            sel = args[0] if args else 'body'
            print(ev(ws, '(document.querySelector(%s)||document.body).outerHTML' % json.dumps(sel), 1))
        elif cmd == 'eval':
            print(json.dumps(ev(ws, args[0], 1), ensure_ascii=False))
        elif cmd == 'click':
            print(ev(ws, "(()=>{var e=document.querySelector(%s);if(!e)return 'NOT_FOUND';e.click();return 'CLICKED'})()" % json.dumps(args[0]), 1))
        elif cmd == 'count':
            print(ev(ws, 'document.querySelectorAll(%s).length' % json.dumps(args[0]), 1))
        elif cmd == 'send':
            # 发送前请务必先核验 .user-info-wrap 姓名+公司；本命令只做输入框填充与点击
            txt = args[0]
            rpc(ws, 20, 'Runtime.evaluate', {'expression': "(()=>{var e=document.querySelector('.chat-input');if(e){e.focus();e.innerHTML=''}return e?'ok':'no'})()"})
            time.sleep(0.3)
            rpc(ws, 21, 'Input.insertText', {'text': txt})
            time.sleep(0.6)
            st = json.loads(rpc(ws, 22, 'Runtime.evaluate', {'returnByValue': True, 'expression': "(()=>{var b=document.querySelector('.btn-send');return b?JSON.stringify({dis:b.disabled}):'null'})()"})['result']['result']['value'] or 'null')
            if st and not st.get('dis'):
                rpc(ws, 23, 'Runtime.evaluate', {'expression': "(()=>{var b=document.querySelector('.btn-send');if(b)b.click();return 'sent'})()", 'userGesture': True})
                time.sleep(1.2)
                print('SENT: ' + txt[:40])
            else:
                print('NOT_SENT state=' + json.dumps(st, ensure_ascii=False))
        elif cmd == 'screenshot':
            path = args[0]
            r = rpc(ws, 10, 'Page.captureScreenshot', {'format': 'png'})
            data = r.get('result', {}).get('data')
            if data:
                open(path, 'wb').write(base64.b64decode(data))
                print('SAVED ' + path)
            else:
                print(json.dumps(r, ensure_ascii=False)[:400])
        else:
            print('unknown cmd: ' + cmd)
    finally:
        ws.close()


if __name__ == '__main__':
    main()
