#!/usr/bin/python3

import os
import re
import argparse
import chardet

def webp_to_jpg(src):
    dst = src + '.jpg'
    os.system('convert \'%s\' \'%s\'' %(src, dst))
    os.system('rm -f \'%s\'' %(src))
    return

def encode_to_utf8(src):
    dst = os.path.basename(src)
    with open(src, 'rb') as f:
        encoding = chardet.detect(f.read()[:1000])['encoding'].upper()
        if encoding in ['GB2312', 'GBK']:
            encoding = 'GB18030'
        print('{} ({}) -> {}'.format(src, encoding, dst))
        os.system('iconv -c -f {} -t utf-8 {} -o {}'.format(encoding, src, dst))

def extract_audio(url):
    m = re.search(r'https://www.youtube.com/watch\?v=[\w_-]*', url)
    if m:
        os.system('yt-dlp --cookies-from-browser chrome --extract-audio \'{}\''.format(m.group(0)))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bgcolor', default='#deb887')
    parser.add_argument('--fontcolor', default='#121212')
    parser.add_argument('--fontsize', default='30px')
    parser.add_argument('--margin', default='50px auto')
    parser.add_argument('--width', default='50ch')
    parser.add_argument('--maxlines', type=int, default=10000)
    args, unparsed = parser.parse_known_args()
    for f in unparsed:
        print(f)
        if f.startswith('https://'):
            extract_audio(f)
        elif f.endswith('.webp'):
            webp_to_jpg(f)
        elif f.endswith('.txt'):
            encode_to_utf8(f)
    return

if __name__ == '__main__':
    main()
