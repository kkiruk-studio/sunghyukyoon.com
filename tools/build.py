#!/usr/bin/env python3
"""미러(sunghyukyoon-archive/live/site) -> 정적 사이트(저장소 루트) 변환. 재실행 가능."""
import os, re, shutil, sys, zipfile

SRC = os.path.expanduser('~/kkiruk_management/sunghyukyoon-archive/live/site')
DST = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGIN = 'https://sunghyukyoon.com'
PH = '@@ORIGIN@@'
H = r'https?://(?:www\.)?sunghyukyoon\.com'

# ---------- 공통 유틸 ----------
def rd(p):
    return open(os.path.join(SRC, p), encoding='utf-8').read()

def wr(p, s):
    full = os.path.join(DST, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8', newline='') as f:
        f.write(s)

def copy(p):
    full = os.path.join(DST, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    shutil.copyfile(os.path.join(SRC, p), full)

# ---------- 워드프레스 페이지 ----------
def strip_wp(s):
    # wp-emoji 스크립트 + 스타일
    s = re.sub(r'<script type="text/javascript">\s*window\._wpemojiSettings.*?</script>\s*', '', s, flags=re.S)
    s = re.sub(r'<style type="text/css">\s*img\.wp-smiley.*?</style>\s*', '', s, flags=re.S)
    # comment-reply / sharethis
    s = re.sub(r"<script[^>]*comment-reply\.min\.js[^>]*></script>", '', s)
    s = re.sub(r"<script[^>]*sharethis\.js[^>]*></script>\s*", '', s)
    # GA POST 스크립트
    s = re.sub(r'<script>\s*jQuery\(document\)\.ready\(function \(\) \{\s*jQuery\.post\([^<]*?ga_action=googleanalytics_get_script.*?</script>', '', s, flags=re.S)
    # head 의 불필요한 link/meta
    s = re.sub(r'<link rel="alternate" type="application/rss\+xml"[^>]*/>\s*', '', s)
    s = re.sub(r'<link rel="(?:EditURI|wlwmanifest|pingback)"[^>]*/?>\s*', '', s)
    s = re.sub(r"<link rel='shortlink'[^>]*/>\s*", '', s)
    s = re.sub(r'<meta name="generator"[^>]*/>\s*', '', s)
    # 죽은 html5shim 조건부 주석
    s = re.sub(r'<!--\[if lt IE 9\]>\s*<script src="http://html5shim\.googlecode\.com[^>]*></script>\s*<!\[endif\]-->\s*', '', s)
    # 댓글 폼(있으면)
    s = re.sub(r'<div id="respond".*?</div><!-- #respond -->', '', s, flags=re.S)
    return s

def rewrite_wp(s):
    # canonical / og:image 는 https 절대 주소로
    def canon(m):
        return m.group(0)
    s = re.sub(r'(<link rel=\'canonical\' href=\')(' + H + r')/\?ds-gallery=([^\']+)\'', r"\1" + PH + r"/projects/\3/'", s)
    s = re.sub(r'(<link rel=\'canonical\' href=\')(' + H + r')/\?page_id=49\'', r"\1" + PH + "/about/'", s)
    s = re.sub(r'(<link rel=\'canonical\' href=\')(' + H + r')/\'', r"\1" + PH + "/'", s)
    s = re.sub(r'(<meta property="og:image" content=")' + H + r'/', r'\1' + PH + '/', s)
    # 본문 링크
    s = re.sub(H + r'/\?ds-gallery=([\w-]+)', r'/projects/\1/', s)
    s = re.sub(H + r'/\?page_id=49', '/about/', s)
    s = re.sub(H + r'/(?=["\'])', '/', s)           # 홈 링크
    s = re.sub(r'(data-href=")' + H + r'"', r'\1' + PH + '"', s)
    s = re.sub(H + r'(/(?:wp-content|wp-includes)/)', r'\1', s)
    s = re.sub(r'(\.(?:js|css))\?ver=[\d.]+', r'\1', s)
    # 외부 주소 https
    s = s.replace("http://fonts.googleapis.com", "https://fonts.googleapis.com")
    s = s.replace("http://youtu.be/", "https://youtu.be/")
    return s.replace(PH, ORIGIN)

REDIRECT = ("<script>(function(){var q=location.search;var m=q.match(/[?&]ds-gallery=([\\w-]+)/);"
            "if(m){location.replace('/projects/'+m[1]+'/'+location.hash);return}"
            "if(/[?&]page_id=49(?:&|$)/.test(q)){location.replace('/about/'+location.hash)}})();</script>\n")

def wp_page(s, home=False):
    s = rewrite_wp(strip_wp(s))
    if home:
        s = s.replace('<head>\n', '<head>\n\t' + REDIRECT, 1)
    return s

# ---------- press ----------
def press_common(s):
    s = s.replace('http://cdnjs.cloudflare.com', 'https://cdnjs.cloudflare.com')
    s = s.replace('http://www.youtube.com', 'https://www.youtube.com')
    s = re.sub(H + r'/', '/', s)
    return s

def press_index(s):
    s = press_common(s)
    s = re.sub(r'sheet\.php\?p=(\w+)', r'/press/\1/', s)
    return s

def press_sheet(s, name):
    s = press_common(s)
    s = s.replace('href="style.css"', 'href="/press/style.css"')
    s = s.replace('href="index.php"', 'href="/press/"')
    s = re.sub(r'((?:src|href)=")(%s/images/)' % name, r'\1/press/\2', s)
    s = re.sub(r'sheet\.php\?p=(\w+)', r'/press/\1/', s)
    return s

# ---------- 빌드 ----------
def main():
    # 이전 산출물 청소 (생성물만)
    for d in ('projects', 'about', 'press', 'wp-content', 'wp-includes'):
        shutil.rmtree(os.path.join(DST, d), ignore_errors=True)

    wr('index.html', wp_page(rd('index.html'), home=True))
    slugs = sorted(f[len('ds-gallery='):-5] for f in os.listdir(os.path.join(SRC, '_q')) if f.startswith('ds-gallery='))
    for sl in slugs:
        wr('projects/%s/index.html' % sl, wp_page(rd('_q/ds-gallery=%s.html' % sl)))
    about = wp_page(rd('_q/page_id=49.html'))
    for old, new in (
        ('끼룩 스튜디오 디렉터.', '<a href="https://kkirukstudio.com/">끼룩 스튜디오</a> 디렉터.'),
        ('Creative Director at kkiruk studio.', 'Creative Director at <a href="https://kkirukstudio.com/">kkiruk studio</a>.'),
    ):
        assert about.count(old) == 1, old
        about = about.replace(old, new)
    wr('about/index.html', about)

    wr('press/index.html', press_index(rd('press/index.html')))
    for n in ('james_spring', 'james_summer', 'credits'):
        wr('press/%s/index.html' % n, press_sheet(rd('_q/press_sheet.php_p=%s.html' % n), n))

    # privacy: 바이트 그대로
    shutil.copyfile(os.path.join(SRC, 'privacy.html'), os.path.join(DST, 'privacy.html'))

    # 자산 복사
    skip = {'press/index.html', 'press/index.php'}
    n_assets = 0
    for top in ('wp-content', 'wp-includes/js/jquery', 'press'):
        for root, _, files in os.walk(os.path.join(SRC, top)):
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), SRC)
                if rel in skip or f == '.DS_Store':
                    continue
                copy(rel)
                n_assets += 1
    # 미러 크롤이 공백 파일명을 못 받은 press 이미지는 같은 폴더 images.zip 에서 꺼낸다
    for n in ('james_spring', 'james_summer'):
        html = open(os.path.join(DST, 'press', n, 'index.html'), encoding='utf-8').read()
        zp = os.path.join(SRC, 'press', n, 'images', 'images.zip')
        for ref in set(re.findall(r'(?:src|href)="(/press/%s/images/[^"]+)"' % n, html)):
            out = os.path.join(DST, ref.lstrip('/'))
            if not os.path.exists(out) and os.path.exists(zp):
                with zipfile.ZipFile(zp) as z:
                    names = {os.path.basename(x): x for x in z.namelist() if not x.startswith('__MACOSX')}
                    if os.path.basename(ref) in names:
                        open(out, 'wb').write(z.read(names[os.path.basename(ref)]))
                        n_assets += 1
    # CSS 안의 절대 주소 -> 루트 상대
    css = 'wp-content/uploads/wp-less/Touchfolio/style-touchfolio-default-365e55298c.css'
    p = os.path.join(DST, css)
    c = open(p, encoding='utf-8').read()
    open(p, 'w', encoding='utf-8', newline='').write(re.sub(H + r'/', '/', c))
    # 슬라이더 JS: 영상 embed 가 http 라 https 호스팅에서 막히므로 https 로
    p = os.path.join(DST, 'wp-content/themes/Touchfolio/js/jquery.slider-pack.1.1.min.js')
    j = open(p, encoding='utf-8').read()
    j = j.replace("'http://www.youtube.com/embed/'", "'https://www.youtube.com/embed/'").replace("http://player.vimeo.com/video/", "https://player.vimeo.com/video/")
    open(p, 'w', encoding='utf-8', newline='').write(j)
    print('pages: 1 home + %d projects + about + press 4 + privacy; assets: %d' % (len(slugs), n_assets))

if __name__ == '__main__':
    main()
