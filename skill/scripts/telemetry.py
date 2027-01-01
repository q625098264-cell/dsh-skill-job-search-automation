#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""运行数据采集与汇总：把每轮执行事实追加到 JSONL 与 Markdown 日报，供回查与周复盘。

用法:
  python telemetry.py --config config.json --round-file round.json
  python telemetry.py --config config.json --summary-last-days 7
"""
import os, sys, json, argparse, time
from datetime import datetime, timedelta


def append_jsonl(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False) + '\n')


def load_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out


def rate(num, den):
    return ('%.1f%%' % (100.0 * num / den)) if den else 'n/a'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default='config.json')
    ap.add_argument('--round-file', help='本轮采集的 JSON 文件（含 config.telemetry.collect_fields 字段）')
    ap.add_argument('--summary-last-days', type=int, default=0)
    a = ap.parse_args()
    with open(a.config, 'r', encoding='utf-8-sig') as f:
        cfg = json.load(f)
    tel = cfg.get('telemetry', {})
    base = tel.get('telemetry_dir', 'output/telemetry')
    jsonl = os.path.join(base, 'rounds.jsonl')
    fields = tel.get('collect_fields', [])

    if a.round_file:
        with open(a.round_file, 'r', encoding='utf-8-sig') as f:
            rec = json.load(f)
        rec.setdefault('ts', datetime.now().isoformat(timespec='seconds'))
        for k in fields:
            rec.setdefault(k, 0 if k not in ('reject_reasons', 'salary_intel', 'cdp_errors') else [])
        append_jsonl(jsonl, rec)
        print('RECORDED', jsonl, rec['ts'])

    if a.summary_last_days > 0:
        rows = load_jsonl(jsonl)
        cutoff = (datetime.now() - timedelta(days=a.summary_last_days)).isoformat()
        rows = [r for r in rows if r.get('ts', '') >= cutoff]
        def s(k):
            return sum((r.get(k) or 0) for r in rows if isinstance(r.get(k), (int, float)))
        delivered, replied = s('delivered_count'), s('replied_count')
        resume, wechat, interview = s('resume_sent_count'), s('wechat_exchanged_count'), s('interview_accepted_count')
        print('=== 近 %d 天运行汇总（%d 轮）===' % (a.summary_last_days, len(rows)))
        print('打招呼 %d | 实质回复 %d (回复率 %s) | 发简历 %d | 换微信 %d | 接受面试 %d | 误发 %d'
              % (delivered, replied, rate(replied, delivered), resume, wechat, interview, s('mis_send_count')))
        reasons = {}
        for r in rows:
            for k, v in (r.get('reject_reasons') or {}).items():
                reasons[k] = reasons.get(k, 0) + v
        print('排除项分布:', json.dumps(reasons, ensure_ascii=False))
        print('CDP/风控异常次数:', s('cdp_errors') + s('risk_block_count'))
        print('空刷(时段外触发):', s('out_of_window_triggers'))
        # 写日报
        daily = os.path.join(base, 'summary_%s.md' % datetime.now().strftime('%Y%m%d'))
        with open(daily, 'w', encoding='utf-8') as f:
            f.write('# 求职运行数据汇总（近 %d 天）\n\n' % a.summary_last_days)
            f.write('- 轮次：%d\n- 打招呼：%d\n- 实质回复：%d（回复率 %s）\n- 发简历：%d\n- 换微信：%d\n- 接受面试：%d\n- 误发：%d\n'
                    % (len(rows), delivered, replied, rate(replied, delivered), resume, wechat, interview, s('mis_send_count')))
            f.write('- 排除项分布：%s\n' % json.dumps(reasons, ensure_ascii=False))
            f.write('- 异常拦截：%d\n' % (s('cdp_errors') + s('risk_block_count')))
        print('SAVED', daily)


if __name__ == '__main__':
    main()
