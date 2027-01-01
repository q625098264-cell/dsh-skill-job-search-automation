#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""环境自检：检查 Python 包、config.json、Chrome、CDP 端口、登录态与代理劫持。

用法: python runtime_check.py [--config config.json] [--port 9222]
退出码: 0=全绿可进入无人值守; 1=有失败项需先修复
"""
import os, sys, json, argparse, importlib, urllib.request, subprocess

for k in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'ALL_PROXY', 'all_proxy']:
    os.environ.pop(k, None)
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))

REQUIRED_PKGS = ['websocket', 'docx', 'requests']
OPTIONAL_PKGS = ['PIL', 'lxml', 'bs4']


def check(label, ok, detail='', fix=''):
    print(('[PASS] ' if ok else '[FAIL] ') + label + ((' | ' + detail) if detail else ''))
    if not ok and fix:
        print('       FIX: ' + fix)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default='config.json')
    ap.add_argument('--port', type=int, default=9222)
    ap.add_argument('--chat-url', default='https://www.zhipin.com/web/geek/chat')
    args = ap.parse_args()

    results = []
    results.append(check('Python >= 3.10', sys.version_info >= (3, 10),
                         sys.version.split()[0], '升级 Python 至 3.10+'))

    for m in REQUIRED_PKGS:
        try:
            importlib.import_module(m)
            results.append(check('pkg ' + m, True))
        except Exception:
            results.append(check('pkg ' + m, False, 'missing',
                                 'pip install websocket-client python-docx requests'))
    for m in OPTIONAL_PKGS:
        try:
            importlib.import_module(m)
            results.append(check('optional pkg ' + m, True))
        except Exception:
            results.append(check('optional pkg ' + m, True, 'not installed (optional)'))

    cfg = None
    if os.path.exists(args.config):
        try:
            with open(args.config, 'r', encoding='utf-8-sig') as f:
                cfg = json.load(f)
            results.append(check('config.json 可解析', True, args.config))
        except Exception as e:
            results.append(check('config.json 可解析', False, str(e), '检查 JSON 格式与 UTF-8 无 BOM'))
    else:
        results.append(check('config.json 存在', False, args.config,
                             '复制 scripts/config.example.json 为 config.json 并完成首次问询'))

    if cfg:
        c = cfg.get('candidate', {})
        r = cfg.get('runtime', {})
        need = [
            ('candidate.city', c.get('city')),
            ('candidate.salary', c.get('salary')),
            ('candidate.priority_categories', c.get('priority_categories')),
            ('runtime.work_start_hour', r.get('work_start_hour')),
            ('runtime.work_end_hour_exclusive', r.get('work_end_hour_exclusive')),
            ('runtime.poll_interval_minutes', r.get('poll_interval_minutes')),
        ]
        missing = [k for k, v in need if not v]
        results.append(check('config 必填项齐全', not missing, ','.join(missing) or 'all present',
                             '按 references/00-intake.md 逐项问询补齐'))

    # Chrome 可执行文件
    chrome_paths = [
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/usr/bin/google-chrome',
    ]
    found = next((p for p in chrome_paths if os.path.exists(p)), None)
    results.append(check('Chrome 已安装', bool(found), found or 'not found',
                         '安装 Google Chrome 桌面版'))

    # CDP 端口（绕过代理）
    cdp_ok = False
    try:
        ver = DIRECT.open('http://127.0.0.1:%d/json/version' % args.port, timeout=5).read().decode('utf-8', 'replace')
        cdp_ok = True
        results.append(check('CDP 端口 %d' % args.port, True, '200'))
    except Exception as e:
        results.append(check('CDP 端口 %d' % args.port, False, str(e)[:80],
                             'subst R: "<User Data>" && chrome --remote-debugging-port=%d --user-data-dir=R:\\ --no-first-run --no-default-browser-check "%s"' % (args.port, args.chat_url)))

    # 代理劫持检测
    if cdp_ok:
        try:
            raw = urllib.request.urlopen('http://127.0.0.1:%d/json/version' % args.port, timeout=5).read().decode('utf-8', 'replace')
            hijack = ('Bad Gateway' in raw or '404' in raw[:100])
            results.append(check('无代理劫持', not hijack,
                                 '代理正常' if not hijack else '本地代理劫持 CDP',
                                 '把 127.0.0.1 / localhost 加入 NO_PROXY，脚本清代理+ProxyHandler({})'))
        except Exception as e:
            results.append(check('无代理劫持', True, '直连模式正常（代理不可用）'))

        # 登录态
        try:
            pages = json.loads(DIRECT.open('http://127.0.0.1:%d/json/list' % args.port, timeout=8).read().decode('utf-8', 'replace'))
            chat = next((p for p in pages if p.get('type') == 'page' and '/web/geek/chat' in p.get('url', '')), None)
            if chat:
                import websocket
                ws = websocket.create_connection(chat['webSocketDebuggerUrl'], timeout=20, suppress_origin=True)
                ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {
                    'expression': "(()=>{var t=document.body.innerText||'';return JSON.stringify({convs:document.querySelectorAll('.friend-content-warp').length,login:(t.includes('扫码登录')||t.includes('验证码登录'))})})()",
                    'returnByValue': True}}))
                while True:
                    d = json.loads(ws.recv())
                    if d.get('id') == 1:
                        st = json.loads(d['result']['result']['value'])
                        break
                ws.close()
                ok = st['convs'] > 0 and not st['login']
                results.append(check('BOSS 登录态', ok, '会话=%s 登录页=%s' % (st['convs'], st['login']),
                                     '请本人扫码登录 BOSS 直聘后重试'))
            else:
                results.append(check('BOSS 聊天页', False, '未找到 chat 标签',
                                     '打开 ' + args.chat_url))
        except Exception as e:
            results.append(check('BOSS 登录态', False, str(e)[:80], '检查 CDP 与登录态'))

    passed = sum(1 for r in results if r)
    print('\n=== %d/%d PASS ===' % (passed, len(results)))
    if passed == len(results):
        print('环境就绪：可进入阶段二（长期无人值守）。')
        return 0
    print('存在失败项：请先按 FIX 修复，再进入阶段二。')
    return 1


if __name__ == '__main__':
    sys.exit(main())
