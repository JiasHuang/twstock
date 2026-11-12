#!/usr/bin/python3
# -*- coding: utf-8 -*-

import os
import argparse
import datetime
import csv
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

import twse
import yfin
import gfin
import xurl

class point:
    def __init__(self, x=None, y=None, idx=None):
        self.x = x
        self.y = y
        self.idx = idx

def load_csv(code, start, end):
    path = '/tmp/{}.csv'.format(code)
    if code.startswith('^') or code.isalpha():
        data = yfin.get_data(code, start, end)
    else:
        ex, name = twse.get_ex_name(code)
        data = yfin.get_data(code, start, end) if ex == 'TSE' else twse.get_data(code, start, end)
    df = pd.DataFrame(data)
    df.to_csv(path, index=False, quotechar='"', quoting=csv.QUOTE_ALL)
    return path

def get_data(code, start, end):
    path = load_csv(code, start, end)
    assert path, 'Not Found'
    new_names = ['date', 'open', 'high', 'low', 'close', 'volume']
    df = pd.read_csv(path, names=new_names, header=0, parse_dates=['date'])

    start_64 = np.datetime64(start)
    end_64 = np.datetime64(end)

    return df[(df['date'] >= start_64) & (df['date'] <= end_64)].copy()

def get_stat(code, days=365):
    d = gfin.query(code)
    if d:
        return {'ma20':d['ma20'], 'ma60':d['ma60'], 'mv':d['mv'], 'days_hi':d['days_hi'], 'days_lo':d['days_lo']}

    end = datetime.datetime.now() - datetime.timedelta(days=1)
    start = end - datetime.timedelta(days=days)
    df = get_data(code, start, end)

    if len(df.index):
        ma20 = round(df['close'].tail(20).mean(), 2)
        ma60 = round(df['close'].tail(60).mean(), 2)
        mv30 = int(df['volume'].tail(30).mean())
        days_hi = df['close'].max()
        days_lo = df['close'].min()
        return {'ma20':ma20, 'ma60':ma60, 'mv':mv30, 'days_hi':days_hi, 'days_lo':days_lo}
    return None

def add_sma(df, days, col='close'):
    vals = df[col].to_numpy()
    sma_vals = [vals[idx-days:idx].mean() if idx >= days else None for idx in range(len(vals))]
    return sma_vals

def add_annual_return(df):
    dates = df['date'].to_numpy()
    closes = df['close'].to_numpy()
    ar = []
    for idx in range(len(closes)):
        years =  (dates[idx] - dates[0]).astype('timedelta64[D]') / np.timedelta64(1, 'D') / 365
        annual_return = ((closes[idx] / closes[0]) ** (1 / years) - 1) * 100 if years else 0
        ar.append(annual_return)
    return ar

def add_pct(df, col_a, col_b):
    vals = [(a / b * 100 - 100) if b else 0 for a, b in zip(df[col_a], df[col_b])]
    return vals

def plot(df, title, output=None, days=20):

    plt.rcParams['font.sans-serif'] = 'SimHei'
    plt.rcParams['axes.unicode_minus'] = False

    fig, ax = plt.subplots(nrows=1, ncols=1, figsize=(16, 8))

    x = df['date'].to_numpy()
    y = df['close'].to_numpy()
    pz = y[-1]

    ax.plot(x, y, zorder=10)
    ax.set_xmargin(0.1)

    ax.set_ylabel('close')
    date_formatter = mdates.DateFormatter('%Y-%m-%d')
    ax.xaxis.set_major_formatter(date_formatter)

    # improve readability by rotating labels
    plt.xticks(rotation=45, ha='right')

    ma20 = df['ma20'].to_numpy()
    ax.plot(x, ma20, color='deeppink', linestyle='dashed', linewidth=1, zorder=1, label='ma20')

    ma60 = df['ma60'].to_numpy()
    ax.plot(x, ma60, color='green', linestyle='dashed', linewidth=1, zorder=0, label='ma60')

    for pct in [-20, -10, 10, 20]:
        new_vals = [v * (100 + pct) / 100 if v else None for v in ma60]
        ax.plot(x, new_vals, color='brown', linestyle='dashed', linewidth=0.5, zorder=0)

    points = []

    for i in range(len(x)):
        a = max(0, i - days)
        b = min(len(x), i + days)
        if (i - a) == np.argmax(y[a:b]) or (i - a) == np.argmin(y[a:b]):
            points.append(point(x[i], y[i], i))

    hi = max(p.y for p in points)
    lo = min(p.y for p in points)

    for pct in [0, -23.6, -38.2, -61.8, -100]:
        v = hi + (hi - lo) * pct / 100
        plt.axhline(y=v, color='grey', linestyle='--', linewidth=1)
        ax.text(ax.get_xlim()[1], v, ' {:.2f} ({}%)'.format(v, pct), color='grey')

    for p in points:
        annual_return = df['ar'].iloc[p.idx]
        ax.text(p.x, p.y, '{} ${} AR {:.0f}'.format(str(p.x)[5:10], p.y, annual_return))

    plt.ylim(lo * 0.95, hi * 1.05)
    plt.title(title, pad=20)
    plt.legend()

    if output:
        plt.savefig(output, format='png')
    else:
        plt.show()

    return

def chart(code, output, days=365):
    end = datetime.datetime.now()
    start = end - datetime.timedelta(days=days)

    df = get_data(code, start, end)
    df['ma20'] = add_sma(df, 20)
    df['ma60'] = add_sma(df, 60)
    df['ar'] = add_annual_return(df)

    name = twse.get_name(code)
    date = df['date'].iloc[-1].strftime('%Y-%m-%d')
    pz = df['close'].iloc[-1]
    y = df['close'].iloc[-2]
    chg_pct = (pz / y - 1) * 100
    ma20 = df['ma20'].iloc[-1] or 0
    ma20_pct = (pz / ma20 - 1) * 100 if ma20 else 0
    ma60 = df['ma60'].iloc[-1] or 0
    ma60_pct = (pz / ma60 - 1) * 100 if ma60 else 0
    hi = max(df['close'].to_numpy())
    lo = min(df['close'].to_numpy())
    r = (pz - hi) / (hi - lo) * 100
    ar = df['ar'].iloc[-1]

    title = '[{}] [{}] {} ${} ({:+.2f}%)'.format(date, code, name, pz, chg_pct)
    title += '\nMA20 {:.2f} ({:+.2f}%) MA60 {:.2f} ({:+.2f}%) 高低比 {:.2f} 年化率 {:.2f}'.format(ma20, ma20_pct, ma60, ma60_pct, r, ar)

    if not output:
        pd.set_option('display.max_rows', None)
        print(df.tail(60).round(2))

    plot(df, title, output)
    return

def main():

    parser = argparse.ArgumentParser()
    parser.add_argument('-c', '--code', default='0050')
    parser.add_argument('-v', '--verbose', action="store_true")
    parser.add_argument('-o', '--output')
    args, unparsed = parser.parse_known_args()

    xurl.set_verbose(args.verbose)

    code = unparsed[0] if len(unparsed) else args.code
    chart(code, args.output)

    return

if __name__ == '__main__':
    main()
