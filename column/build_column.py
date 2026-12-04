#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""벨라리치 칼럼 페이지(/column/)를 만듭니다.

_column.src.html 의 __CSS__ / __LOGO__ / __FORM__ 자리를 채워 column/index.html 을 만들고,
옆에 bellarich-deploy/ 가 있으면 그쪽 column/ 으로 복사합니다.

    cd bellarich-site && python3 column/build_column.py
    (또는 build.py 맨 끝에서 함께 호출됩니다 — build.py 한 번이면 메인·플랜·칼럼이 모두 만들어집니다)
"""
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
SRC = os.path.join(HERE, '_column.src.html')
OUT = os.path.join(HERE, 'index.html')
DEPLOY = os.path.join(os.path.dirname(SITE), 'bellarich-deploy')

# 상담 신청 링크 — 메인 페이지(build.py의 FORM)·플랜 상세와 같은 구글 폼 응답 주소
FORM = 'https://docs.google.com/forms/d/1pvpYq1jJblmrxjHUQeo-nbmB_C3n87T8OCYVzhN5aZE/viewform'


def build(css, logo):
    """메인 페이지의 <style> 내용과 로고 스프라이트를 받아 column/index.html 을 씁니다."""
    page = open(SRC, encoding='utf-8').read()
    page = (page
            .replace('__CSS__', css)
            .replace('__LOGO__', logo)
            .replace('__FORM__', FORM))
    left = re.findall(r'__[A-Z0-9_]+__', page)
    if left:
        raise SystemExit('column: unreplaced placeholder(s): %s' % sorted(set(left)))
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(page)
    print('written', OUT, len(page.encode('utf-8')), 'bytes')
    return OUT


def copy_to_deploy(path=OUT):
    if os.path.isdir(DEPLOY):
        dst = os.path.join(DEPLOY, os.path.relpath(path, SITE))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(path, dst)
        print('copied to', dst)
        return dst
    print('deploy folder not found — skipped copy')
    return None


def main():
    src = open(os.path.join(SITE, '_index.src.html'), encoding='utf-8').read()
    m = re.search(r'<style>(.*?)</style>', src, re.S)
    if not m:
        raise SystemExit('column: _index.src.html 에서 <style> 을 찾지 못했습니다')
    logo = open(os.path.join(SITE, 'assets', 'logo-symbol.html'), encoding='utf-8').read()
    return copy_to_deploy(build(m.group(1), logo))


if __name__ == '__main__':
    main()
