#!/usr/bin/env python3
"""episodes.json から多言語サイト一式を生成する。

使い方: python3 build_site.py
生成物: index.html（日本語）/ en.html / ko.html / zh.html / sitemap.xml / robots.txt
        creature/NNN[-lang].html（クリーチャー個別ページ×4言語）
- episodes.json を編集したら、このスクリプトを実行すると全ページが再生成される。
- 公開中／公開予定の表示判定は、閲覧者のブラウザ側で「閲覧日」と各話の公開日を
  比較して行うため、予約分は公開日を過ぎると自動でリンク表示に切り替わる。

ネタバレ防止（2026-12-01 追加仕様・範囲明確化済み。全言語で適用）:
- 原則は「公開中（eff() が live）だけ本名表示、それ以外は全てマスク」。
  公開予定・制作中・制作予定・日付未定を含め、未公開は一律マスク側に倒す。
- マスク中は名前を「？？？」にし、フック文は各言語のティーザー文に差し替え、
  サムネイル枠も「？？？」表示にする。No.・公開日・バッジ・分類は表示する。
- マスク判定は閲覧日ベース（公開日を過ぎれば自動で本名＋サムネ＋リンク表示）。
- 検索は公開中以外の名前を対象外にする（本名で検索してもヒットしない）。
  各言語ページでは、その言語の名前だけが検索対象になる。

多言語対応（2026-12-01 追加）:
- 言語別ページ生成: index.html=日本語 / en.html=英語 / ko.html=韓国語 / zh.html=中国語（簡体字）。
- 各ページ右上に言語スイッチャー（JA/EN/KO/ZH）。
- クリーチャー名は episodes.json の name_en / name_ko / name_zh を使用。
  フック文は hook_en / hook_ko / hook_zh（公開済み・予約済み・制作中分のみ整備。
  制作予定分は常時マスク表示のため未整備でよい）。

SEO（2026-12-01 追加）:
- 各言語ページに canonical（自己参照）と hreflang（ja/en/ko/zh + x-default）を相互設定。
- OGP / Twitterカードを各言語で設定。og:image は No.001 の YouTube サムネイル。
- JSON-LD（WebSite + ItemList、公開中のみ）を各言語ページに埋め込む。
- sitemap.xml（4言語 + privacy）と robots.txt（sitemap 明記）を生成する。

マップモード（2026-12-01 追加）:
- 各言語トップページ左上に「図鑑／マップ」モード切替トグル（言語スイッチャーと
  同じ .top-controls 群に配置。2026-12-01 オーナー指示で右上→左上へ移動）。
- マップは Leaflet.js（CDN）+ Esri World Dark Gray Base（APIキー不要。当初使った
  CARTO basemaps が「API KEY REQUIRED」のプレースホルダ画像を返すようになったため
  2026-12-01 に切替。地名は World Dark Gray Reference 層を重ねて表示）。ピンは全300体分。
- 地域データは episodes.json の region_ja/en/ko/zh + lat/lng（全300件整備済み）。
- マップ用データ（MAP_DATA）は {no, lat, lng} のみで、名前・フックは一切含めない。
  region ラベルは生成時点で公開中の分だけ付ける。未公開のポップアップは
  「？？？」＋分類＋公開日＋ティーザーのみ（地域名も出さない。ヒントはピンの位置だけ）。
  公開判定はカードと同じ eff()（閲覧日ベース）で、公開日を過ぎればピンの中身も
  再生成なしで自動的に本名表示に切り替わる（名前・フックは EPISODES 側から引く）。
- 密集対策に Leaflet.markercluster を使用（世界観デザインの丸バッジ＋件数）。

追加機能4点（2026-12-01 追加）:
- スペック強化: episodes.json の stats（length_m / weight_kg / danger 1-100 /
  status）を個別ページ対象57件に整備。個別ページでは公開中のみ図鑑カード風の
  スペック欄（体長・体重・危険度バー＋ステータス）を表示する。未公開ページには
  数字自体が正体のヒントになるため一切出さない（開示は名前・フックと同じ
  生成時 is_live 判定に連動）。
- VS比較モード: vs[-lang].html を生成。VS_DATA は生成時点で公開中の話だけに
  絞り、未公開の名前・スペック・地域を含めない。2体選ぶと比較バー＋勝敗表示、
  ランダム対決ボタン付き。公開が増えれば再生成で自動的に増える。
- ガチャ: 「今日の一体」セクションはオーナー判断で撤去（トップの主役は
  図鑑グリッド）。最上部バーのガチャボタンは公開中からランダムで1体を選び、
  その個別ページへ直接遷移する（結果をページ内には表示しない）。
- シェアボタン: 公開中の個別ページと各言語トップに X / Threads / LINE を設置。

デザイン（2026-12-01 リニューアル）:
  80年代アメリカ映画ポスター×アメコミ。深海の紺黒に黄・赤・シアンのポップ3色、
  ロゴ風タイトル（金属グラデーション＋太い縁取り＋ハードシャドウ）、
  サンバースト＋ハーフトーン、太枠＋ベタ影のカード、傾けたステッカー風No.バッジ。
"""
import datetime
import html as html_lib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://world-creature-zukan.github.io"
CHANNEL_URL = "https://www.youtube.com/@world_creature_zukan"
PLAYLIST_URL = "https://www.youtube.com/playlist?list=PLOZLUPs_fgis"
OG_IMAGE = "https://i.ytimg.com/vi/74kCrlILI5k/hqdefault.jpg"
GA_MEASUREMENT_ID = "G-6SFC29E32K"
GA_SNIPPET = """<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=__GA_ID__"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', '__GA_ID__');
</script>""".replace("__GA_ID__", GA_MEASUREMENT_ID)
TO_TOP_HTML = """<style>
#toTop{position:fixed;right:16px;bottom:16px;z-index:1200;width:54px;height:54px;border-radius:50%;
 background:#101736;color:#ffd23f;border:3px solid #ffd23f;box-shadow:0 4px 0 #000,0 8px 18px rgba(0,0,0,.5);
 font-family:inherit;font-weight:900;font-size:11px;line-height:1.05;cursor:pointer;
 display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;
 opacity:0;pointer-events:none;transform:translateY(8px);transition:opacity .25s,transform .25s;}
#toTop .arr{font-size:15px;line-height:1;}
#toTop.show{opacity:1;pointer-events:auto;transform:none;}
#toTop:active{transform:translateY(3px);box-shadow:0 1px 0 #000,0 4px 10px rgba(0,0,0,.5);}
</style>
<button id="toTop" type="button" aria-label="Back to top"><span class="arr">▲</span><span>TOP</span></button>
<script>
(function(){
  var btn = document.getElementById("toTop");
  if (!btn) return;
  function onScroll(){
    var mw = document.getElementById("mapwrap");
    var mapOn = mw && !mw.hidden;
    btn.classList.toggle("show", !mapOn && window.scrollY > 500);
  }
  window.addEventListener("scroll", onScroll, {passive:true});
  window.addEventListener("resize", onScroll);
  btn.addEventListener("click", function(){ window.scrollTo({top:0, behavior:"smooth"}); });
  onScroll();
})();
</script>
"""
ADSENSE_SNIPPET = """<meta name="google-adsense-account" content="ca-pub-1253993109486246">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1253993109486246"
     crossorigin="anonymous"></script>"""

LANG_ORDER = ["ja", "en", "ko", "zh"]
LANG_FILE = {"ja": "index.html", "en": "en.html", "ko": "ko.html", "zh": "zh.html"}
LANG_LABEL = {"ja": "JA", "en": "EN", "ko": "KO", "zh": "ZH"}
OG_LOCALE = {"ja": "ja_JP", "en": "en_US", "ko": "ko_KR", "zh": "zh_CN"}

# 分類コンポーネント（「・」区切りの各要素）の翻訳
CAT_MAP = {
    "実在": {"en": "Real", "ko": "실존", "zh": "真实"},
    "古代": {"en": "Ancient", "ko": "고대", "zh": "古代"},
    "深海": {"en": "Deep Sea", "ko": "심해", "zh": "深海"},
    "危険": {"en": "Dangerous", "ko": "위험", "zh": "危险"},
    "身近な危険": {"en": "Everyday Danger", "ko": "일상의 위험", "zh": "身边的危险"},
    "身近": {"en": "Familiar", "ko": "친근한", "zh": "常见"},
    "UMA": {"en": "UMA", "ko": "UMA", "zh": "UMA"},
    "伝説": {"en": "Legend", "ko": "전설", "zh": "传说"},
    "オリジナル": {"en": "Original", "ko": "오리지널", "zh": "原创"},
    "偉人": {"en": "Great Humans", "ko": "위인", "zh": "伟人"},
    "絶滅": {"en": "Extinct", "ko": "멸종", "zh": "灭绝"},
    "特例": {"en": "Special", "ko": "특례", "zh": "特例"},
    "陸": {"en": "Land", "ko": "육지", "zh": "陆地"},
    "海": {"en": "Sea", "ko": "바다", "zh": "海洋"},
    "鳥": {"en": "Birds", "ko": "새", "zh": "鸟类"},
    "人類": {"en": "Hominins", "ko": "인류", "zh": "人类"},
    "空": {"en": "Sky", "ko": "하늘", "zh": "空中"},
}
CAT_NOTE = {"（ヘビ代表）": {"en": " (Snake Pick)", "ko": " (뱀 대표)", "zh": "（蛇类代表）"}}

CHIP_KEYS = ["実在", "古代", "深海", "危険", "身近な危険", "身近", "UMA", "伝説", "オリジナル", "偉人", "絶滅", "特例"]
CHIP_LABEL = {k: {"ja": k, **CAT_MAP[k]} for k in CHIP_KEYS}

LANGS = {
    "ja": {
        "site_name": "世界クリーチャー図鑑",
        "title": "世界クリーチャー図鑑｜本当にいる生き物300体！深海・古代・危険・UMAの全300話収録",
        "desc": "YouTubeチャンネル「世界クリーチャー図鑑」の公式サイト。深海・古代・危険・UMA・伝説・オリジナルまで、本当にいる（かもしれない）生き物300体を動画で解き明かす図鑑です。全300話を収録し、各話の解説・スペック・生息地マップを掲載しています。",
        "catch": '本当にいる生き物、<span class="n300">300体</span>。',
        "sub": "深海・古代・危険・UMA・伝説――名前は知っているのに、実像は知らない生き物たちを、記録と実測で解き明かす図鑑チャンネルの公式サイトです。全300話、収録完了。",
        "btn_sub": "▶ チャンネル登録",
        "btn_list": "本編プレイリスト",
        "lbl_live": "公開中", "lbl_soon": "公開予定", "lbl_all": "全クリーチャー",
        "unit": "体",
        "search_ph": "名前で検索（例：メガロドン、トラ、クラーケン）",
        "search_aria": "名前で検索",
        "foot_yt": "YouTubeチャンネル", "foot_privacy": "プライバシーポリシー", "foot_about": "このサイトについて",
        "itemlist_name": "公開中のクリーチャー一覧",
        "mode_zukan": "図鑑", "mode_map": "マップ",
        "vs_btn": "⚔ VS対決", "today_title": "今日の一体", "gacha_btn": "🎲 ランダムガチャ",
        "vs_short": "⚔ VS", "gacha_short": "🎲 ガチャ",
        "share_lbl": "シェア",
        "js": {
            "map_detail": "図鑑ページへ", "map_watch": "▶ 動画を見る",
            "all": "すべて",
            "teaser": "その正体は、公開日の18:00に明かされる――乞うご期待！",
            "empty": "見つかりませんでした。別の名前や分類で探してみてください。",
            "badge_live": "公開中", "badge_planned": "制作予定", "badge_making": "制作中",
            "badge_early": "先行公開",
            "soon_fmt": "{d} 18:00公開予定", "making_suffix": "・{d}公開予定",
            "date_fmt": "{m}月{d}日",
        },
    },
    "en": {
        "site_name": "World Creature Zukan",
        "title": "World Creature Zukan | 300 Creatures That Really Exist — All 300 Episodes: Deep-Sea, Ancient, Dangerous & Cryptids",
        "desc": "Official site of the World Creature Zukan YouTube channel. All 300 episodes collected: creatures that really exist (or just might) — deep-sea, ancient, dangerous, cryptids, legends and originals — with an entry, specs and habitat map for each.",
        "catch": 'Creatures that really exist — <span class="n300">300</span> of them.',
        "sub": "Deep sea, ancient, dangerous, cryptids and legends — creatures whose names you know but whose true forms you don't, examined through records and measurements. All 300 episodes, complete.",
        "btn_sub": "▶ Subscribe",
        "btn_list": "Episode Playlist",
        "lbl_live": "Published", "lbl_soon": "Coming Soon", "lbl_all": "All Creatures",
        "unit": "",
        "search_ph": "Search by name (e.g. Megalodon, Tiger, Kraken)",
        "search_aria": "Search by name",
        "foot_yt": "YouTube Channel", "foot_privacy": "Privacy Policy", "foot_about": "About",
        "itemlist_name": "Published Creatures",
        "mode_zukan": "Zukan", "mode_map": "Map",
        "vs_btn": "⚔ VS Battle", "today_title": "Creature of the Day", "gacha_btn": "🎲 Random Draw",
        "vs_short": "⚔ VS", "gacha_short": "🎲 Gacha",
        "share_lbl": "Share",
        "js": {
            "map_detail": "View entry", "map_watch": "▶ Watch video",
            "all": "All",
            "teaser": "Its identity will be revealed at 18:00 on release day — stay tuned!",
            "empty": "No matches found. Try another name or category.",
            "badge_live": "Published", "badge_planned": "Planned", "badge_making": "In Production",
            "badge_early": "Early Release",
            "soon_fmt": "Coming {d} at 18:00", "making_suffix": " · out {d}",
            "date_fmt": "{mon} {d}",
        },
    },
    "ko": {
        "site_name": "세계 크리처 도감",
        "title": "세계 크리처 도감 | 진짜로 존재하는 생물 300종! 심해·고대·위험·UMA 전 300편 수록",
        "desc": "유튜브 채널 '세계 크리처 도감' 공식 사이트. 심해·고대·위험·UMA·전설·오리지널까지, 진짜로 존재하는 (어쩌면 존재할지도 모르는) 생물 300종을 영상으로 파헤치는 도감입니다. 전 300편을 수록하고 각 편의 해설·스펙·서식지 지도를 게재합니다.",
        "catch": '진짜로 존재하는 생물, <span class="n300">300종</span>.',
        "sub": "심해·고대·위험·UMA·전설―― 이름은 알지만 실체는 모르는 생물들을 기록과 실측으로 파헤치는 도감 채널의 공식 사이트입니다. 전 300편 수록 완료.",
        "btn_sub": "▶ 채널 구독",
        "btn_list": "본편 재생목록",
        "lbl_live": "공개 중", "lbl_soon": "공개 예정", "lbl_all": "전체 크리처",
        "unit": "종",
        "search_ph": "이름으로 검색 (예: 메갈로돈, 호랑이, 크라켄)",
        "search_aria": "이름으로 검색",
        "foot_yt": "YouTube 채널", "foot_privacy": "개인정보 처리방침", "foot_about": "사이트 소개",
        "itemlist_name": "공개 중인 크리처 목록",
        "mode_zukan": "도감", "mode_map": "지도",
        "vs_btn": "⚔ VS 대결", "today_title": "오늘의 크리처", "gacha_btn": "🎲 랜덤 뽑기",
        "vs_short": "⚔ VS", "gacha_short": "🎲 뽑기",
        "share_lbl": "공유",
        "js": {
            "map_detail": "도감 페이지로", "map_watch": "▶ 영상 보기",
            "all": "전체",
            "teaser": "그 정체는 공개일 18:00에 밝혀진다―― 기대하시라!",
            "empty": "찾을 수 없습니다. 다른 이름이나 분류로 검색해 보세요.",
            "badge_live": "공개 중", "badge_planned": "제작 예정", "badge_making": "제작 중",
            "badge_early": "선공개",
            "soon_fmt": "{d} 18:00 공개 예정", "making_suffix": " · {d} 공개 예정",
            "date_fmt": "{m}월 {d}일",
        },
    },
    "zh": {
        "site_name": "世界生物图鉴",
        "title": "世界生物图鉴 | 真实存在的300种生物！深海·古代·危险·UMA全300集收录",
        "desc": "YouTube频道「世界生物图鉴」官方网站。从深海、古代、危险、UMA、传说到原创，真实存在（也许存在）的300种生物，用记录与实测逐一揭秘。已收录全部300集，并掲載每集解说、规格与栖息地地图。",
        "catch": '真实存在的生物，<span class="n300">300种</span>。',
        "sub": "深海、古代、危险、UMA、传说——那些只闻其名、不见真容的生物，用记录与实测逐一揭秘。全300集收录完成。",
        "btn_sub": "▶ 订阅频道",
        "btn_list": "正片播放列表",
        "lbl_live": "已发布", "lbl_soon": "即将发布", "lbl_all": "全部生物",
        "unit": "种",
        "search_ph": "按名称搜索（例如：巨齿鲨、虎、克拉肯）",
        "search_aria": "按名称搜索",
        "foot_yt": "YouTube频道", "foot_privacy": "隐私政策", "foot_about": "关于本站",
        "itemlist_name": "已发布生物列表",
        "mode_zukan": "图鉴", "mode_map": "地图",
        "vs_btn": "⚔ VS对决", "today_title": "今日生物", "gacha_btn": "🎲 随机抽取",
        "vs_short": "⚔ VS", "gacha_short": "🎲 抽取",
        "share_lbl": "分享",
        "js": {
            "map_detail": "查看图鉴页", "map_watch": "▶ 观看视频",
            "all": "全部",
            "teaser": "它的真面目将在发布日18:00揭晓——敬请期待！",
            "empty": "没有找到。请换个名称或分类试试。",
            "badge_live": "已发布", "badge_planned": "计划中", "badge_making": "制作中",
            "badge_early": "提前发布",
            "soon_fmt": "{d} 18:00发布", "making_suffix": " · {d}发布",
            "date_fmt": "{m}月{d}日",
        },
    },
}

# ===== クリーチャー個別ページ（SEO施策・2026-12-01追加） =====
# 対象は公開中＋公開予定＋制作中のみ。制作予定（planned）はページを作らない
# （薄いページの量産回避）。ステータスが進めば再生成で自動的に増える。
DETAIL_STATUSES = ("published", "scheduled", "in_production")
DETAIL_SUFFIX = {"ja": "", "en": "-en", "ko": "-ko", "zh": "-zh"}

DETAIL_STRINGS = {
    "ja": {"watch": "▶ YouTubeで動画を見る", "date": "公開日",
           "prev": "← 前のクリーチャー", "next": "次のクリーチャー →",
           "back": "図鑑トップへ戻る",
           "spec_title": "図鑑スペック", "spec_length": "体長", "spec_weight": "体重",
           "spec_danger": "危険度", "spec_status": "ステータス", "share": "シェア"},
    "en": {"watch": "▶ Watch on YouTube", "date": "Release date",
           "prev": "← Previous creature", "next": "Next creature →",
           "back": "Back to the Zukan top",
           "spec_title": "Zukan Specs", "spec_length": "Length", "spec_weight": "Weight",
           "spec_danger": "Danger", "spec_status": "Status", "share": "Share"},
    "ko": {"watch": "▶ YouTube에서 영상 보기", "date": "공개일",
           "prev": "← 이전 크리처", "next": "다음 크리처 →",
           "back": "도감 톱으로 돌아가기",
           "spec_title": "도감 스펙", "spec_length": "몸길이", "spec_weight": "몸무게",
           "spec_danger": "위험도", "spec_status": "상태", "share": "공유"},
    "zh": {"watch": "▶ 在YouTube观看视频", "date": "发布日期",
           "prev": "← 上一个生物", "next": "下一个生物 →",
           "back": "返回图鉴首页",
           "spec_title": "图鉴数据", "spec_length": "体长", "spec_weight": "体重",
           "spec_danger": "危险度", "spec_status": "状态", "share": "分享"},
}

# 生息ステータス区分（episodes.json の stats.status）の表示名
STAT_STATUS = {
    "extinct":     {"ja": "絶滅", "en": "Extinct", "ko": "멸종", "zh": "灭绝"},
    "endangered":  {"ja": "絶滅危惧", "en": "Endangered", "ko": "멸종 위기", "zh": "濒危"},
    "extant":      {"ja": "現生", "en": "Living", "ko": "현존", "zh": "现存"},
    "legend":      {"ja": "伝説", "en": "Legend", "ko": "전설", "zh": "传说"},
    "unconfirmed": {"ja": "未確認", "en": "Unconfirmed", "ko": "미확인", "zh": "未确认"},
    "original":    {"ja": "オリジナル", "en": "Original", "ko": "오리지널", "zh": "原创"},
}

# ===== VS比較モード（2026-12-01追加） =====
VS_SUFFIX = {"ja": "", "en": "-en", "ko": "-ko", "zh": "-zh"}
VS_STRINGS = {
    "ja": {"title": "クリーチャーVS対決", "pick": "対決する2体を選ぼう",
           "random": "🎲 ランダム対決", "win": "WIN",
           "length": "体長", "weight": "体重", "danger": "危険度",
           "detail": "図鑑ページへ", "region": "生息地域"},
    "en": {"title": "Creature VS Battle", "pick": "Pick two creatures to battle",
           "random": "🎲 Random Battle", "win": "WIN",
           "length": "Length", "weight": "Weight", "danger": "Danger",
           "detail": "View entry", "region": "Habitat"},
    "ko": {"title": "크리처 VS 대결", "pick": "대결할 2종을 고르자",
           "random": "🎲 랜덤 대결", "win": "WIN",
           "length": "몸길이", "weight": "몸무게", "danger": "위험도",
           "detail": "도감 페이지로", "region": "서식 지역"},
    "zh": {"title": "生物VS对决", "pick": "选择两只生物对决",
           "random": "🎲 随机对决", "win": "WIN",
           "length": "体长", "weight": "体重", "danger": "危险度",
           "detail": "查看图鉴页", "region": "栖息地"},
}

TEMPLATE = r"""<!DOCTYPE html>
<html lang="%%HTML_LANG%%">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
%%GA_TAG%%
%%FAVICON%%
<title>%%TITLE%%</title>
<meta name="description" content="%%DESC%%">
<link rel="canonical" href="%%CANONICAL%%">
%%HREFLANG%%
<meta property="og:title" content="%%TITLE%%">
<meta property="og:description" content="%%DESC%%">
<meta property="og:type" content="website">
<meta property="og:url" content="%%CANONICAL%%">
<meta property="og:site_name" content="%%SITE_NAME%%">
<meta property="og:locale" content="%%OG_LOCALE%%">
<meta property="og:image" content="%%OG_IMAGE%%">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="%%TITLE%%">
<meta name="twitter:description" content="%%DESC%%">
<meta name="twitter:image" content="%%OG_IMAGE%%">
<script type="application/ld+json">
%%JSONLD%%
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@700;800&family=Zen+Kaku+Gothic+New:wght@700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.css">
<style>
  :root{
    --bg:#04060f; --bg2:#081026; --panel:#0d173a; --panel2:#080f26;
    --text:#f2f0e6; --muted:#a9b2cf; --line2:#2c3d78;
    --yellow:#ffd23f; --red:#ff4136; --cyan:#2fc4ff;
    --live:#2fe07c; --soon:#ffb02e; --making:#2fc4ff; --planned:#6b7699;
    --display:"Zen Kaku Gothic New","Hiragino Kaku Gothic ProN","Hiragino Sans","Noto Sans JP","Yu Gothic",sans-serif;
    --pop:"M PLUS Rounded 1c","Hiragino Maru Gothic ProN","Hiragino Sans","Noto Sans JP","Yu Gothic",sans-serif;
  }
  *{box-sizing:border-box; margin:0; padding:0;}
  body{
    background:
      radial-gradient(rgba(130,160,255,.07) 1.2px, transparent 1.4px),
      linear-gradient(180deg,var(--bg) 0%,var(--bg2) 55%,var(--bg) 100%);
    background-size:22px 22px, 100% 100%;
    color:var(--text); font-family:"Hiragino Kaku Gothic ProN","Hiragino Sans",
    "Noto Sans JP","Yu Gothic UI","Yu Gothic",Meiryo,sans-serif; line-height:1.6;
    overflow-x:hidden;}
  a{color:inherit;}
  ::selection{background:var(--yellow); color:#191100;}

  /* ===== 左上コントロール（言語＋モード切替＋VS＋ガチャを1行に統一） ===== */
  .top-controls{position:absolute; top:14px; left:14px; z-index:20; display:flex;
    flex-direction:row; flex-wrap:nowrap; align-items:center; gap:8px;}
  .bar-btn{display:inline-flex; align-items:center; justify-content:center; flex:0 0 auto;
    font-family:var(--pop); font-weight:800; font-size:.85rem; letter-spacing:.03em;
    padding:0 14px; height:40px; line-height:1; border:3px solid #000; border-radius:10px;
    box-shadow:4px 4px 0 #000; text-decoration:none; cursor:pointer; white-space:nowrap;}
  .bar-btn:active{transform:translate(2px,2px); box-shadow:2px 2px 0 #000;}
  .bar-vs{background:var(--yellow); color:#191100;}
  .bar-gacha{background:linear-gradient(180deg,#ff5a3c,#e8232a); color:#fff;}
  .lang-dd{position:relative; display:inline-flex; flex:0 0 auto;}
  .lang-dd select{appearance:none; -webkit-appearance:none; font-family:var(--pop);
    font-weight:800; font-size:.85rem; letter-spacing:.06em; height:40px; line-height:1;
    padding:0 30px 0 12px; border:3px solid #000; border-radius:10px;
    background:var(--yellow); color:#191100; box-shadow:4px 4px 0 #000; cursor:pointer;}
  .lang-dd::after{content:"\25BE"; position:absolute; right:11px; top:50%;
    transform:translateY(-52%); font-size:.78rem; font-weight:900; color:#191100;
    pointer-events:none;}

  /* ===== ヒーロー：映画ポスター ===== */
  header{position:relative; overflow:hidden; padding:96px 20px 40px; text-align:center;
    background:
      repeating-conic-gradient(from -90deg at 50% -12%, rgba(255,210,63,.07) 0deg 6deg, transparent 6deg 13deg),
      radial-gradient(ellipse at 50% -10%, rgba(47,196,255,.20), transparent 55%),
      radial-gradient(ellipse at 88% 0%, rgba(255,65,54,.13), transparent 50%),
      linear-gradient(180deg,#0a1434 0%, #050914 88%);
    border-bottom:6px solid #000;}
  .hero-video{position:absolute; inset:0; width:100%; height:100%; object-fit:cover; z-index:0;}
  header::before{content:""; position:absolute; inset:0; z-index:1;
    background:linear-gradient(180deg, rgba(4,6,15,.52), rgba(4,6,15,.28) 42%, rgba(4,6,15,.84));}
  header>*{position:relative; z-index:2;}
  header::after{z-index:3;}
  @media (prefers-reduced-motion: reduce){.hero-video{display:none;}}
  header::after{content:""; position:absolute; left:0; right:0; bottom:0; height:10px;
    background:repeating-linear-gradient(45deg,var(--yellow) 0 18px,#07070a 18px 36px);}
  .logo{display:inline-block; font-family:var(--pop); font-size:.85rem; font-weight:800;
    letter-spacing:.32em; color:#fff; background:linear-gradient(180deg,#ff5a3c,#e8232a);
    border:3px solid #000; border-radius:8px; box-shadow:5px 5px 0 #000;
    padding:6px 16px 6px 20px; transform:rotate(-2.5deg);}
  h1{font-family:var(--display); font-size:clamp(26px,8.4vw,72px); font-weight:900;
    letter-spacing:.02em; line-height:1.18; white-space:nowrap; margin:.28em 0 .12em;
    background:linear-gradient(180deg,#fff8d0 0%,#ffd23f 34%,#ff9a1f 62%,#ff5e1a 88%,#e83a12 100%);
    -webkit-background-clip:text; background-clip:text; color:transparent;
    -webkit-text-stroke:2px #140a00;
    filter:drop-shadow(4px 4px 0 rgba(0,0,0,.92)) drop-shadow(11px 11px 0 rgba(255,65,54,.38));}
  html[lang="en"] h1{font-size:clamp(21px,6.2vw,60px); letter-spacing:.01em;}
  .catch{font-family:var(--display); font-size:clamp(1.05rem,3.4vw,1.55rem); font-weight:900;
    letter-spacing:.05em; color:#fff; -webkit-text-stroke:1.2px rgba(0,0,0,.9);
    text-shadow:3px 3px 0 #000;}
  .catch .n300{color:var(--yellow); font-size:1.32em; -webkit-text-stroke:1.2px #000;
    text-shadow:4px 4px 0 #000;}
  .sub{color:var(--muted); font-size:.92rem; margin:.7em auto 0; max-width:660px;}
  .cta{margin-top:24px; display:flex; gap:14px; justify-content:center; flex-wrap:wrap;}
  .btn{display:inline-block; font-family:var(--pop); padding:12px 26px; border-radius:12px;
    font-weight:800; text-decoration:none; font-size:.95rem; border:3px solid #000;
    box-shadow:6px 6px 0 rgba(0,0,0,.65); transition:transform .12s, box-shadow .12s;}
  .btn:active{transform:translate(3px,3px); box-shadow:3px 3px 0 rgba(0,0,0,.65);}
  .btn-sub{background:linear-gradient(180deg,#ff5a3c,#e8232a); color:#fff; transform:rotate(-1.2deg);}
  .btn-sub:hover{transform:rotate(0deg) translateY(-2px);}
  .btn-list{background:#0d173a; color:var(--cyan); border-color:var(--cyan);
    box-shadow:6px 6px 0 rgba(0,0,0,.65);}
  .btn-list:hover{color:#fff;}
  .btn-vs{background:var(--yellow); color:#191100; transform:rotate(1.2deg);}
  .btn-vs:hover{transform:rotate(0deg) translateY(-2px);}

  /* ===== シェアボタン ===== */
  .share-row{display:flex; gap:9px; align-items:center; flex-wrap:wrap; margin-top:16px;}
  .share-row .share-lbl{font-family:var(--pop); font-size:.8rem; font-weight:800;
    color:var(--muted); letter-spacing:.1em;}
  .share-btn{display:inline-flex; align-items:center; justify-content:center; min-height:42px;
    padding:8px 18px; border-radius:9px; border:2.5px solid #000; box-shadow:3px 3px 0 #000;
    font-family:var(--pop); font-weight:800; font-size:.85rem; text-decoration:none; color:#fff;}
  .share-btn:active{transform:translate(2px,2px); box-shadow:1px 1px 0 #000;}
  .share-x{background:#000; border-color:#3a3f4d;}
  .share-threads{background:#1c1c22;}
  .share-line{background:#06c755; color:#06330f;}
  footer .share-row{justify-content:center; margin:0 0 14px;}

  /* ===== 統計：能力値パネル ===== */
  .stats{display:grid; grid-template-columns:repeat(3,1fr); gap:16px;
    max-width:780px; margin:36px auto 8px; padding:0 16px;}
  .stat{background:linear-gradient(180deg,#14235c,#0a1230); border:3px solid #000;
    border-top:9px solid var(--cyan); border-radius:10px; box-shadow:8px 8px 0 rgba(0,0,0,.6);
    padding:16px 10px 14px; text-align:center;}
  .stat.live{border-top-color:var(--live);}
  .stat.soon{border-top-color:var(--soon);}
  .stat .num{font-family:var(--display); font-size:clamp(1.8rem,5.6vw,2.9rem); font-weight:900;
    line-height:1.1; text-shadow:3px 3px 0 rgba(0,0,0,.65); white-space:nowrap;}
  .stat.live .num{color:var(--live);} .stat.soon .num{color:var(--soon);}
  .stat .lbl{font-family:var(--pop); font-size:.8rem; font-weight:800; color:var(--text);
    letter-spacing:.16em; margin-top:3px; white-space:nowrap;}
  .stat.all{border:3px solid var(--yellow); border-top:9px solid var(--red);
    background:linear-gradient(180deg,#42101c,#0d1030);
    transform:rotate(-1.6deg) scale(1.05); z-index:1;}
  .stat.all .num{font-size:clamp(2.3rem,7.2vw,3.7rem); color:var(--yellow);
    text-shadow:4px 4px 0 #000;}

  /* ===== 検索・絞り込み ===== */
  main{max-width:1180px; margin:0 auto; padding:26px 16px 70px;}
  .controls{position:sticky; top:0; z-index:10; padding:14px 0 12px;
    background:linear-gradient(180deg,#050914 78%,transparent);}
  .search{width:100%; padding:13px 18px; border-radius:10px; border:3px solid var(--line2);
    box-shadow:6px 6px 0 rgba(0,0,0,.5); background:var(--panel2); color:var(--text);
    font-size:1rem; outline:none;}
  .search:focus{border-color:var(--yellow);}
  .search::placeholder{color:#7787b3;}
  .chips{display:flex; gap:9px; flex-wrap:wrap; margin-top:14px;}
  .chip{font-family:var(--pop); padding:6px 15px; border-radius:8px; border:2.5px solid var(--line2);
    box-shadow:3px 3px 0 rgba(0,0,0,.5); cursor:pointer; background:var(--panel2);
    color:var(--muted); font-size:.85rem; font-weight:800; user-select:none;
    transition:transform .1s;}
  .chip:hover{transform:translateY(-1px); color:var(--text);}
  .chip.on{background:var(--yellow); color:#191100; border-color:#000; box-shadow:3px 3px 0 #000;}

  /* ===== カード：コミックパネル ===== */
  .grid{display:grid; grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); gap:18px; margin-top:20px;}
  .card{background:linear-gradient(180deg,var(--panel),var(--panel2));
    border:3px solid var(--line2); border-radius:12px; overflow:hidden;
    box-shadow:6px 6px 0 rgba(0,0,0,.55); display:flex; flex-direction:column;
    text-decoration:none; transition:transform .15s, box-shadow .15s, border-color .15s;}
  a.card:hover{transform:translate(-2px,-4px); box-shadow:11px 13px 0 rgba(0,0,0,.55);
    border-color:var(--yellow);}
  .media{position:relative; display:block;}
  .thumb{aspect-ratio:16/9; background:#05070f; display:block; width:100%; object-fit:cover;}
  .thumb-ph{aspect-ratio:16/9; display:flex; align-items:center; justify-content:center;
    background:
      radial-gradient(rgba(47,196,255,.16) 1.6px, transparent 1.8px),
      radial-gradient(ellipse at 50% 120%, rgba(47,196,255,.18), transparent 70%), #060b1e;
    background-size:15px 15px, 100% 100%;
    font-family:var(--display); font-size:3rem; font-weight:900; letter-spacing:.05em;
    color:transparent; -webkit-text-stroke:2px #3d5a94;}
  .thumb-ph.q{font-size:2.1rem; letter-spacing:.12em; -webkit-text-stroke:2px var(--yellow);}
  .sticker{position:absolute; top:10px; left:10px; z-index:2; font-family:var(--pop);
    font-size:.78rem; font-weight:800; letter-spacing:.08em; color:#191100;
    background:var(--yellow); border:2.5px solid #000; border-radius:6px;
    box-shadow:3px 3px 0 #000; padding:3px 10px; transform:rotate(-5deg);}
  .card:nth-child(even) .sticker{transform:rotate(3.5deg); background:var(--cyan);}
  .card:nth-child(3n) .sticker{background:var(--red); color:#fff;}
  .body{padding:13px 15px 15px; display:flex; flex-direction:column; gap:6px; flex:1;}
  .name{font-size:1.12rem; font-weight:900; line-height:1.35;}
  .cat{display:inline-block; align-self:flex-start; font-size:.72rem; font-weight:800;
    color:var(--yellow); border:2px solid rgba(255,210,63,.55); padding:1px 9px; border-radius:6px;}
  .hook{font-size:.85rem; color:var(--muted); flex:1;}
  .badges{display:flex; gap:6px; flex-wrap:wrap; margin-top:4px;}
  .badge{font-family:var(--pop); font-size:.72rem; font-weight:800; padding:3px 10px;
    border-radius:6px; letter-spacing:.04em; border:2px solid #000; box-shadow:2px 2px 0 #000;}
  .b-live{background:var(--live); color:#04140a;}
  .b-soon{background:var(--soon); color:#1d1200;}
  .b-making{background:var(--making); color:#03141d;}
  .b-planned{background:#39466e; color:#cfd8f5; border-color:#101736; box-shadow:2px 2px 0 rgba(0,0,0,.6);}
  .b-early{background:var(--red); color:#fff; transform:rotate(-2deg);}
  .card.planned{opacity:.6;}
  .empty{grid-column:1/-1; text-align:center; color:var(--muted); padding:44px 0;}

  /* ===== モード切替トグル ===== */
  .mode-toggle{display:flex; align-items:stretch; height:40px; flex:0 0 auto;
    border:3px solid #000; border-radius:10px; overflow:hidden;
    box-shadow:4px 4px 0 #000; background:var(--panel2);}
  .mt-btn{display:inline-flex; align-items:center; justify-content:center; flex:0 0 auto;
    font-family:var(--pop); font-weight:800; font-size:.88rem; letter-spacing:.05em;
    white-space:nowrap; line-height:1;
    padding:0 18px; background:transparent; color:var(--muted); border:0; cursor:pointer;}
  .mt-btn + .mt-btn{border-left:3px solid #000;}
  .mt-btn.on{background:var(--yellow); color:#191100;}

  /* ===== マップモード ===== */
  #mapwrap{margin-top:20px;}
  #map{height:min(70vh,640px); min-height:420px; border:3px solid #000; border-radius:12px;
    box-shadow:8px 8px 0 rgba(0,0,0,.55); background:#05070f; z-index:1;}
  .leaflet-container{font-family:inherit; background:#05070f;}
  .map-fallback{display:flex; align-items:center; justify-content:center; height:100%;
    min-height:420px; color:var(--muted); font-family:var(--pop); font-weight:800;
    padding:20px; text-align:center;}
  .pin-wrap,.cluster-wrap{background:transparent; border:0;}
  .pin{width:32px; height:32px; border-radius:50%; border:2.5px solid #000;
    display:flex; align-items:center; justify-content:center; font-family:var(--pop);
    font-weight:800; font-size:.68rem; box-shadow:2px 2px 0 rgba(0,0,0,.6); cursor:pointer;}
  .pin-live{background:var(--yellow); color:#191100;}
  .pin-soon{background:#39466e; color:var(--yellow);}
  .cluster-badge{width:46px; height:46px; border-radius:50%; background:var(--cyan);
    border:3px solid #000; box-shadow:3px 3px 0 #000; display:flex; align-items:center;
    justify-content:center; font-family:var(--pop); font-weight:800; color:#03141d;
    font-size:1rem;}
  .cz-popup .leaflet-popup-content-wrapper{background:var(--panel); color:var(--text);
    border:3px solid #000; border-radius:12px; box-shadow:6px 6px 0 rgba(0,0,0,.6);}
  .cz-popup .leaflet-popup-content{margin:13px 15px; line-height:1.55; font-size:.9rem;}
  .cz-popup .leaflet-popup-tip{background:var(--panel); border:2px solid #000;}
  .cz-popup a.leaflet-popup-close-button{color:var(--text); font-size:22px;
    width:34px; height:34px; line-height:30px; padding:0; z-index:10;}
  .pop-thumb{display:block; width:100%; border-radius:8px; aspect-ratio:16/9; object-fit:cover;
    background:#05070f;}
  .pop-thumb-ph{aspect-ratio:16/9; display:flex; align-items:center; justify-content:center;
    border-radius:8px; background:#060b1e; font-family:var(--display); font-size:1.6rem;
    font-weight:900; letter-spacing:.12em; color:transparent; -webkit-text-stroke:1.5px var(--yellow);}
  .pop-no{display:inline-block; font-family:var(--pop); font-size:.7rem; font-weight:800;
    letter-spacing:.08em; color:#191100; background:var(--yellow); border:2px solid #000;
    border-radius:5px; box-shadow:2px 2px 0 #000; padding:2px 8px; transform:rotate(-4deg);
    margin-top:10px;}
  .pop-name{font-size:1.08rem; font-weight:900; line-height:1.35; margin-top:7px;}
  .pop-cat{display:inline-block; font-size:.7rem; font-weight:800; color:var(--yellow);
    border:2px solid rgba(255,210,63,.55); padding:1px 8px; border-radius:6px; margin-top:6px;}
  .pop-region{color:var(--cyan); font-size:.82rem; font-weight:700; margin-top:7px;}
  .pop-hook{font-size:.85rem; color:var(--muted); margin-top:6px;}
  .pop-badges{margin-top:8px;}
  .pop-btns{display:flex; gap:8px; margin-top:11px;}
  .pop-btn{flex:1; display:flex; align-items:center; justify-content:center; min-height:46px;
    text-align:center; font-family:var(--pop); font-weight:800; font-size:.85rem;
    text-decoration:none; padding:10px 8px; border-radius:9px; border:2.5px solid #000;
    box-shadow:3px 3px 0 #000;}
  .pop-btn.detail{background:var(--panel2); color:var(--cyan);}
  .pop-btn.watch{background:linear-gradient(180deg,#ff5a3c,#e8232a); color:#fff;}

  footer{border-top:4px solid var(--yellow); background:#05070f;
    padding:28px 16px 40px; text-align:center; color:var(--muted); font-size:.85rem;}
  footer a{color:var(--cyan); text-decoration:none; font-weight:700;}
  footer .links{display:flex; gap:22px; justify-content:center; flex-wrap:wrap; margin-bottom:10px;}

  @media (max-width:640px){
    header{padding:108px 16px 30px;}
    .top-controls{top:10px; left:10px; right:10px; gap:6px;}
    .lang-dd select{height:34px; font-size:.72rem; padding:0 23px 0 9px;
      border-width:2.5px; border-radius:9px; box-shadow:2.5px 2.5px 0 #000;}
    .lang-dd::after{right:8px; font-size:.68rem;}
    .mode-toggle{height:34px; border-width:2.5px; border-radius:9px;
      box-shadow:2.5px 2.5px 0 #000;}
    .mt-btn{font-size:.76rem; padding:0 10px;}
    .bar-btn{font-size:.76rem; padding:0 10px; height:34px; border-width:2.5px;
      box-shadow:2.5px 2.5px 0 #000;}
    .logo{font-size:.72rem; letter-spacing:.22em; padding:5px 12px 5px 15px;}
    h1{font-size:clamp(25px,8.4vw,72px); -webkit-text-stroke:1.5px #140a00;
      filter:drop-shadow(3px 3px 0 rgba(0,0,0,.92)) drop-shadow(7px 7px 0 rgba(255,65,54,.38));}
    .catch{white-space:nowrap; font-size:clamp(.95rem,4.6vw,1.55rem);}
    .sub{text-align:left; font-size:15px; line-height:1.9;}
    .cta{gap:10px;}
    .btn{padding:11px 20px; font-size:.9rem;}
    .stats{gap:8px; padding:0 4px; margin-top:28px;}
    .stat{min-width:0; padding:11px 4px 10px; border-top-width:7px; box-shadow:5px 5px 0 rgba(0,0,0,.6);}
    .stat .num{font-size:clamp(1.25rem,6vw,2.9rem);}
    .stat.all{border-top-width:7px;}
    .stat.all .num{font-size:clamp(1.6rem,7.6vw,3.7rem);}
    .stat .lbl{font-size:11px; letter-spacing:.06em;}
    main{padding:20px 12px 56px;}
    .chip{padding:5px 11px; font-size:.8rem;}
    .grid{grid-template-columns:repeat(2,1fr); gap:11px;}
    .thumb-ph{font-size:1.9rem; -webkit-text-stroke:1.5px #3d5a94;}
    .thumb-ph.q{font-size:1.35rem; -webkit-text-stroke:1.5px var(--yellow);}
    .sticker{font-size:.68rem; padding:2px 8px; top:8px; left:8px;}
    .body{padding:10px 11px 12px; gap:5px;}
    .name{font-size:.98rem;}
    .hook{font-size:.78rem;}
    .badge{font-size:.66rem; padding:2px 8px;}
    #map{height:70vh; min-height:460px;}
    .cz-popup .leaflet-popup-content{margin:11px 12px;}
  }
  @media (max-width:400px){
    .top-controls{gap:5px;}
    .lang-dd select{height:34px; font-size:.7rem; padding:0 21px 0 8px;}
    .lang-dd::after{right:7px;}
    .mt-btn{font-size:.72rem; padding:0 8px;}
    .bar-btn{font-size:.72rem; padding:0 8px; height:34px;}
  }
</style>
</head>
<body>
<header>
  <video class="hero-video" autoplay muted loop playsinline preload="metadata" poster="hero_poster.jpg" aria-hidden="true">
    <source src="hero_loop.mp4" type="video/mp4">
  </video>
  <div class="top-controls">
    %%LANG_SWITCH%%
    <div class="mode-toggle" role="group" aria-label="View mode">
      <button type="button" class="mt-btn on" id="modeZukan">▦ %%MODE_ZUKAN%%</button>
      <button type="button" class="mt-btn" id="modeMap">📍 %%MODE_MAP%%</button>
    </div>
    <a class="bar-btn bar-vs" href="%%VS_FILE%%">%%VS_SHORT%%</a>
    <button type="button" class="bar-btn bar-gacha" id="gachaBtnTop">%%GACHA_SHORT%%</button>
  </div>
  <div class="logo">WORLD CREATURE ZUKAN</div>
  <h1>%%H1%%</h1>
  <p class="catch">%%CATCH%%</p>
  <p class="sub">%%SUB%%</p>
  <div class="cta">
    <a class="btn btn-sub" href="https://www.youtube.com/@world_creature_zukan?sub_confirmation=1" target="_blank" rel="noopener">%%BTN_SUB%%</a>
    <a class="btn btn-list" href="https://www.youtube.com/playlist?list=PLOZLUPs_fgis" target="_blank" rel="noopener">%%BTN_LIST%%</a>
  </div>
  <div class="stats">
    <div class="stat live"><div class="num" id="stLive">-</div><div class="lbl">%%LBL_LIVE%%</div></div>
    <div class="stat soon"><div class="num" id="stSoon">-</div><div class="lbl">%%LBL_SOON%%</div></div>
    <div class="stat all"><div class="num" id="stAll">300</div><div class="lbl">%%LBL_ALL%%</div></div>
  </div>
</header>
<main>
  <div class="controls" id="controls">
    <input class="search" id="q" type="search" placeholder="%%SEARCH_PH%%" aria-label="%%SEARCH_ARIA%%">
    <div class="chips" id="chips"></div>
  </div>
  <div class="grid" id="grid"></div>
  <div id="mapwrap" hidden>
    <div id="map"></div>
  </div>
</main>
<footer>
  %%SHARE_ROW%%
  <div class="links">
    <a href="https://www.youtube.com/@world_creature_zukan" target="_blank" rel="noopener">%%FOOT_YT%%</a>
    <a href="https://www.youtube.com/playlist?list=PLOZLUPs_fgis" target="_blank" rel="noopener">%%BTN_LIST%%</a>
    <a href="about.html">%%FOOT_ABOUT%%</a>
    <a href="privacy.html">%%FOOT_PRIVACY%%</a>
  </div>
  <div>© %%SITE_NAME%%</div>
</footer>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>
<script>
const EPISODES = %%DATA%%;
const MAP_DATA = %%MAP_DATA%%;
const DETAIL_SUFFIX = "%%DETAIL_SUFFIX%%";
const S = %%STRINGS%%;
const CHIP_DEFS = %%CHIPS%%;
const pad = n => String(n).padStart(2, "0");
const now = new Date();
const todayStr = now.getFullYear() + "-" + pad(now.getMonth() + 1) + "-" + pad(now.getDate());
const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

function eff(e){
  if (e.status === "published" || (e.youtube_url && e.date && e.date <= todayStr)) return "live";
  if (e.status === "in_production") return "making";
  if (e.status === "scheduled") return "soon";
  return "planned";
}
function fmtDate(d){ if(!d) return ""; const p = d.split("-"); return S.date_fmt.replace("{m}", Number(p[1])).replace("{d}", Number(p[2])).replace("{mon}", MONTHS[Number(p[1]) - 1]); }
function ytId(url){ return url ? url.split("/").pop() : ""; }
function esc(s){ return String(s||"").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

let curChip = "__all__";
let curQuery = "";

function renderChips(){
  const wrap = document.getElementById("chips");
  const defs = [["__all__", S.all], ...CHIP_DEFS.filter(([k]) => EPISODES.some(e => e.catk.includes(k)))];
  wrap.innerHTML = "";
  defs.forEach(([k, label]) => {
    const el = document.createElement("span");
    el.className = "chip" + (k === curChip ? " on" : "");
    el.textContent = label;
    el.onclick = () => { curChip = k; renderChips(); render(); };
    wrap.appendChild(el);
  });
}

function render(){
  const grid = document.getElementById("grid");
  const list = EPISODES.filter(e => {
    if (!(curChip === "__all__" || e.catk.includes(curChip))) return false;
    if (!curQuery) return true;
    const s = eff(e);
    if (s !== "live") return false; /* 公開中以外はネタバレ防止のため名前を検索対象外にする */
    return e.name.toLowerCase().includes(curQuery.toLowerCase());
  });
  if (!list.length){
    grid.innerHTML = '<div class="empty">' + esc(S.empty) + '</div>';
    return;
  }
  grid.innerHTML = list.map(e => {
    const st = eff(e);
    const no = "No." + String(e.no).padStart(3, "0");
    let badge = "";
    if (st === "live") badge = '<span class="badge b-live">' + esc(S.badge_live) + '</span>';
    else if (st === "soon") badge = '<span class="badge b-soon">' + esc(S.soon_fmt.replace("{d}", fmtDate(e.date))) + '</span>';
    else if (st === "making") badge = '<span class="badge b-making">' + esc(S.badge_making + (e.date ? S.making_suffix.replace("{d}", fmtDate(e.date)) : "")) + '</span>';
    else badge = '<span class="badge b-planned">' + esc(S.badge_planned) + '</span>';
    if (e.no === 298) badge += '<span class="badge b-early">' + esc(S.badge_early) + '</span>';
    const masked = (st !== "live"); /* 公開中以外は全てネタバレ防止マスク（デフォルトはマスク側） */
    const media = (st === "live" && e.youtube_url)
      ? '<img class="thumb" loading="lazy" src="https://i.ytimg.com/vi/' + ytId(e.youtube_url) + '/hqdefault.jpg" alt="' + esc(e.name) + '">'
      : '<div class="thumb-ph' + (masked ? ' q' : '') + '">' + (masked ? '？？？' : esc(e.name)) + '</div>';
    const dispName = masked ? '？？？' : esc(e.name);
    const dispHook = masked ? esc(S.teaser) : (e.hook ? esc(e.hook) : '');
    const inner = '<div class="media">' + media + '<div class="sticker">' + no + '</div></div>' +
      '<div class="body">' +
      '<div class="name">' + dispName + '</div>' +
      '<span class="cat">' + esc(e.category) + '</span>' +
      '<p class="hook">' + dispHook + '</p>' +
      '<div class="badges">' + badge + '</div></div>';
    if (e.detail) return '<a class="card" href="creature/' + String(e.no).padStart(3, "0") + DETAIL_SUFFIX + '.html">' + inner + '</a>';
    return st === "live"
      ? '<a class="card" href="' + e.youtube_url + '" target="_blank" rel="noopener">' + inner + '</a>'
      : '<div class="card' + (st === "planned" ? " planned" : "") + '">' + inner + '</div>';
  }).join("");
}

function renderStats(){
  let live = 0, soon = 0;
  EPISODES.forEach(e => { const s = eff(e); if (s === "live") live++; else if (s === "soon" || s === "making") soon++; });
  document.getElementById("stLive").textContent = live + S.unit;
  document.getElementById("stSoon").textContent = soon + S.unit;
  document.getElementById("stAll").textContent = EPISODES.length + S.unit;
}

document.getElementById("q").addEventListener("input", ev => { curQuery = ev.target.value.trim(); render(); });
renderChips(); renderStats(); render();

/* ===== ランダムガチャ（最上部バーのボタン） =====
   公開中からランダムで1体を選び、その個別ページへ直接遷移する。
   結果をページ内に表示はしない（トップの主役は図鑑グリッド）。 */
function drawGacha(){
  const pool = EPISODES.filter(e => eff(e) === "live" && e.detail);
  if (pool.length){
    const e = pool[Math.floor(Math.random() * pool.length)];
    location.href = "creature/" + String(e.no).padStart(3, "0") + DETAIL_SUFFIX + ".html";
    return;
  }
  const live = EPISODES.filter(e => eff(e) === "live" && e.youtube_url);
  if (live.length) location.href = live[Math.floor(Math.random() * live.length)].youtube_url;
}
document.getElementById("gachaBtnTop").addEventListener("click", drawGacha);

/* ===== マップモード（世界クリーチャーマップ） =====
   MAP_DATA は {no, lat, lng} のみ（+公開中のみ region）。
   名前・フックは EPISODES 側から引き、公開判定はカードと同じ eff() を使う。
   未公開のポップアップには本名・フック・地域名を一切出さない。 */
const EP_BY_NO = {};
EPISODES.forEach(e => { EP_BY_NO[e.no] = e; });
let mapObj = null;

function badgeHtml(e){
  const st = eff(e);
  if (st === "live") return '<span class="badge b-live">' + esc(S.badge_live) + '</span>';
  if (st === "soon") return '<span class="badge b-soon">' + esc(S.soon_fmt.replace("{d}", fmtDate(e.date))) + '</span>';
  if (st === "making") return '<span class="badge b-making">' + esc(S.badge_making + (e.date ? S.making_suffix.replace("{d}", fmtDate(e.date)) : "")) + '</span>';
  return '<span class="badge b-planned">' + esc(S.badge_planned) + '</span>';
}

function popupHtml(c){
  const e = EP_BY_NO[c.no];
  if (!e) return "";
  const st = eff(e);
  const no = "No." + String(e.no).padStart(3, "0");
  if (st === "live"){
    let h = e.youtube_url ? '<img class="pop-thumb" loading="lazy" src="https://i.ytimg.com/vi/' + ytId(e.youtube_url) + '/hqdefault.jpg" alt="' + esc(e.name) + '">' : '<div class="pop-thumb-ph">' + esc(e.name) + '</div>';
    h += '<span class="pop-no">' + no + '</span>';
    h += '<div class="pop-name">' + esc(e.name) + '</div>';
    h += '<span class="pop-cat">' + esc(e.category) + '</span>';
    if (c.region) h += '<div class="pop-region">📍 ' + esc(c.region) + '</div>';
    if (e.hook) h += '<p class="pop-hook">' + esc(e.hook) + '</p>';
    h += '<div class="pop-btns">';
    if (e.detail) h += '<a class="pop-btn detail" href="creature/' + String(e.no).padStart(3, "0") + DETAIL_SUFFIX + '.html">' + esc(S.map_detail) + '</a>';
    if (e.youtube_url) h += '<a class="pop-btn watch" href="' + e.youtube_url + '" target="_blank" rel="noopener">' + esc(S.map_watch) + '</a>';
    h += '</div>';
    return h;
  }
  /* 未公開：？？？＋分類＋公開日バッジ＋ティーザーのみ（リンク・地域名なし） */
  let h = '<div class="pop-thumb-ph">？？？</div>';
  h += '<span class="pop-no">' + no + '</span>';
  h += '<div class="pop-name">？？？</div>';
  h += '<span class="pop-cat">' + esc(e.category) + '</span>';
  h += '<div class="pop-badges badges">' + badgeHtml(e) + '</div>';
  h += '<p class="pop-hook">' + esc(S.teaser) + '</p>';
  return h;
}

function initMap(){
  if (mapObj) return;
  const el = document.getElementById("map");
  if (typeof L === "undefined"){
    el.innerHTML = '<div class="map-fallback">MAP — https://world-creature-zukan.github.io/</div>';
    return;
  }
  mapObj = L.map("map", {
    center: [22, 10], zoom: 2, minZoom: 2, maxZoom: 11,
    worldCopyJump: true, tap: true, dragging: true,
    touchZoom: true, doubleClickZoom: true, scrollWheelZoom: true,
    zoomSnap: 0.25, wheelPxPerZoomLevel: 90
  });
  /* ベースマップは Esri World Dark Gray Base（APIキー不要）。
     CARTO basemaps は「API KEY REQUIRED」のプレースホルダ画像を返すように
     なったため 2026-12-01 に切り替え。地名ラベルは Reference 層を重ねる。 */
  const esriAttr = 'Tiles &copy; Esri &mdash; Esri, HERE, Garmin, &copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors, and the GIS user community';
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}", {
    attribution: esriAttr, maxZoom: 16
  }).addTo(mapObj);
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}", {
    attribution: "", maxZoom: 16
  }).addTo(mapObj);
  let layer;
  if (L.markerClusterGroup){
    layer = L.markerClusterGroup({
      maxClusterRadius: 55, spiderfyOnMaxZoom: true, showCoverageOnHover: false,
      zoomToBoundsOnClick: true,
      iconCreateFunction: cluster => L.divIcon({
        html: '<div class="cluster-badge">' + cluster.getChildCount() + '</div>',
        className: "cluster-wrap", iconSize: [46, 46]
      })
    });
  } else {
    layer = L.layerGroup();
  }
  MAP_DATA.forEach(c => {
    const e = EP_BY_NO[c.no];
    if (!e) return;
    const live = eff(e) === "live";
    const icon = L.divIcon({
      className: "pin-wrap",
      html: '<div class="pin ' + (live ? "pin-live" : "pin-soon") + '">' + (live ? e.no : "?") + '</div>',
      iconSize: [32, 32], iconAnchor: [16, 16]
    });
    const marker = L.marker([c.lat, c.lng], { icon: icon, title: live ? e.name : "？？？" });
    marker.bindPopup(() => popupHtml(c), { maxWidth: 300, className: "cz-popup", closeButton: true });
    layer.addLayer(marker);
  });
  layer.addTo(mapObj);
}

function setMode(m){
  const isMap = (m === "map");
  document.getElementById("modeZukan").classList.toggle("on", !isMap);
  document.getElementById("modeMap").classList.toggle("on", isMap);
  document.getElementById("controls").style.display = isMap ? "none" : "";
  document.getElementById("grid").style.display = isMap ? "none" : "";
  const wrap = document.getElementById("mapwrap");
  wrap.hidden = !isMap;
  if (isMap){
    initMap();
    if (mapObj) setTimeout(() => mapObj.invalidateSize(), 60);
  }
}
document.getElementById("modeZukan").addEventListener("click", () => setMode("zukan"));
document.getElementById("modeMap").addEventListener("click", () => setMode("map"));
</script>
%%TOTOP%%</body>
</html>
"""


H1_TEXT = {"ja": "世界クリーチャー図鑑", "en": "World Creature Zukan",
           "ko": "세계 크리처 도감", "zh": "世界生物图鉴"}


def page_url(lang):
    return SITE + "/" if lang == "ja" else f"{SITE}/{LANG_FILE[lang]}"


def cat_keys(cat):
    """分類文字列がマッチするチップキー一覧（従来の JS catKeys と同じ判定）。"""
    return [k for k in CHIP_KEYS if cat == k or cat.startswith(k + "・") or ("・" + k) in cat]


def translate_category(cat, lang):
    if lang == "ja":
        return cat
    parts = []
    for tok in cat.split("・"):
        note_out = ""
        for note, tr in CAT_NOTE.items():
            if tok.endswith(note):
                tok = tok[: -len(note)]
                note_out = tr[lang]
                break
        parts.append(CAT_MAP.get(tok, {}).get(lang, tok) + note_out)
    return "・".join(parts) if lang in ("ja", "zh") else " · ".join(parts)


def name_of(e, lang):
    if lang == "ja":
        return e["name"]
    return e.get(f"name_{lang}") or e["name"]


def hook_of(e, lang):
    if lang == "ja":
        return e.get("hook") or ""
    return e.get(f"hook_{lang}") or e.get("hook") or ""


def episode_view(e, lang):
    return {
        "no": e["no"],
        "name": name_of(e, lang),
        "category": translate_category(e["category"], lang),
        "catk": cat_keys(e["category"]),
        "hook": hook_of(e, lang),
        "status": e["status"],
        "date": e.get("date"),
        "youtube_url": e.get("youtube_url"),
        "detail": e["status"] in DETAIL_STATUSES,
    }


def is_live(e, today):
    return e["status"] == "published" or (
        bool(e.get("youtube_url")) and e.get("date") and e["date"] <= today)


def region_of(e, lang):
    if lang == "ja":
        return e.get("region_ja") or ""
    return e.get(f"region_{lang}") or e.get("region_ja") or ""


def map_data(episodes, lang, today):
    """マップ用データ。{no, lat, lng} のみを基本とし、名前・フックは一切含めない。
    region ラベルは生成時点で公開中の分だけ付ける（未公開分の地域名は出さない）。
    未公開分は座標と No. だけが分かり、本名とは紐づかない形にする。"""
    out = []
    for e in episodes:
        if e.get("lat") is None or e.get("lng") is None:
            continue
        rec = {"no": e["no"], "lat": e["lat"], "lng": e["lng"]}
        if is_live(e, today):
            rec["region"] = region_of(e, lang)
        out.append(rec)
    return out


def build_jsonld(episodes, lang, today):
    L = LANGS[lang]
    items = []
    for e in episodes:
        if is_live(e, today):
            items.append({
                "@type": "ListItem",
                "position": len(items) + 1,
                "name": name_of(e, lang),
                "url": e["youtube_url"],
            })
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": L["site_name"],
                "url": page_url(lang),
                "inLanguage": lang,
                "description": L["desc"],
                "sameAs": [CHANNEL_URL],
            },
            {
                "@type": "ItemList",
                "name": L["itemlist_name"],
                "numberOfItems": len(items),
                "itemListElement": items,
            },
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=1)


def favicon_links(prefix):
    """ファビコン一式への <link> 群。prefix は個別ページ用の "../" など。
    favicon.svg はチャンネルアイコンのPNGを埋め込んだテキストファイル
    （GitHubコネクタの push が UTF-8 のみ対応のため、バイナリの ico/PNG は
    別途 GitHub Web UI 等のバイナリ経路で配置する。リンクは先行して入れてある）。"""
    return (
        f'<link rel="icon" type="image/svg+xml" href="{prefix}favicon.svg">\n'
        f'<link rel="icon" href="{prefix}favicon.ico" sizes="any">\n'
        f'<link rel="icon" type="image/png" sizes="32x32" href="{prefix}favicon-32.png">\n'
        f'<link rel="icon" type="image/png" sizes="192x192" href="{prefix}icon-192.png">\n'
        f'<link rel="icon" type="image/png" sizes="512x512" href="{prefix}icon-512.png">\n'
        f'<link rel="apple-touch-icon" sizes="180x180" href="{prefix}apple-touch-icon.png">'
    )


def vs_filename(lang):
    return f"vs{VS_SUFFIX[lang]}.html"


def vs_url(lang):
    return f"{SITE}/{vs_filename(lang)}"


def lang_select_html(current, url_for):
    """言語切替プルダウン。[JA ▾] の単一セレクトで、選ぶとその言語ページへ遷移する。
    url_for は言語コード→そのページでの相対URLを返す関数。"""
    opts = "".join(
        f'<option value="{url_for(l)}"' + (' selected' if l == current else "") +
        f'>{LANG_LABEL[l]}</option>' for l in LANG_ORDER)
    return ('<span class="lang-dd"><select class="lang-select" aria-label="Language" '
            'onchange="if(this.value)location.href=this.value">'
            f'{opts}</select></span>')


def share_row_html(text, url, label):
    """X / Threads / LINE のシェアボタン行（公開ページ専用）。"""
    from urllib.parse import quote
    t = quote(text)
    u = quote(url, safe="")
    esc = lambda s: html_lib.escape(str(s or ""), quote=True)
    return (
        '<div class="share-row"><span class="share-lbl">' + esc(label) + '</span>'
        f'<a class="share-btn share-x" href="https://twitter.com/intent/tweet?text={t}&amp;url={u}" target="_blank" rel="noopener">X</a>'
        f'<a class="share-btn share-threads" href="https://www.threads.net/intent/post?text={t}%20{u}" target="_blank" rel="noopener">Threads</a>'
        f'<a class="share-btn share-line" href="https://social-plugins.line.me/lineit/share?url={u}" target="_blank" rel="noopener">LINE</a></div>'
    )


def build_page(episodes, lang, today):
    L = LANGS[lang]
    hreflang = "\n".join(
        f'<link rel="alternate" hreflang="{l}" href="{page_url(l)}">' for l in LANG_ORDER)
    hreflang += f'\n<link rel="alternate" hreflang="x-default" href="{page_url("ja")}">'
    switcher = lang_select_html(lang, lambda l: LANG_FILE[l])
    chips = [[k, CHIP_LABEL[k][lang]] for k in CHIP_KEYS]
    strings = dict(L["js"])
    strings["unit"] = L["unit"]
    html = TEMPLATE
    repl = {
        "%%GA_TAG%%": GA_SNIPPET + "\n" + ADSENSE_SNIPPET,
        "%%TOTOP%%": TO_TOP_HTML,
        "%%FAVICON%%": favicon_links(""),
        "%%HTML_LANG%%": lang,
        "%%TITLE%%": L["title"],
        "%%DESC%%": L["desc"],
        "%%CANONICAL%%": page_url(lang),
        "%%HREFLANG%%": hreflang,
        "%%OG_LOCALE%%": OG_LOCALE[lang],
        "%%OG_IMAGE%%": OG_IMAGE,
        "%%SITE_NAME%%": L["site_name"],
        "%%JSONLD%%": build_jsonld(episodes, lang, today),
        "%%LANG_SWITCH%%": switcher,
        "%%H1%%": H1_TEXT[lang],
        "%%CATCH%%": L["catch"],
        "%%SUB%%": L["sub"],
        "%%BTN_SUB%%": L["btn_sub"],
        "%%BTN_LIST%%": L["btn_list"],
        "%%LBL_LIVE%%": L["lbl_live"],
        "%%LBL_SOON%%": L["lbl_soon"],
        "%%LBL_ALL%%": L["lbl_all"],
        "%%SEARCH_PH%%": L["search_ph"],
        "%%SEARCH_ARIA%%": L["search_aria"],
        "%%FOOT_YT%%": L["foot_yt"],
        "%%FOOT_PRIVACY%%": L["foot_privacy"],
        "%%FOOT_ABOUT%%": L["foot_about"],
        "%%DETAIL_SUFFIX%%": DETAIL_SUFFIX[lang],
        "%%MODE_ZUKAN%%": L["mode_zukan"],
        "%%MODE_MAP%%": L["mode_map"],
        "%%VS_FILE%%": vs_filename(lang),
        "%%VS_BTN%%": L["vs_btn"],
        "%%VS_SHORT%%": L["vs_short"],
        "%%GACHA_SHORT%%": L["gacha_short"],
        "%%TODAY_TITLE%%": L["today_title"],
        "%%GACHA_BTN%%": L["gacha_btn"],
        "%%SHARE_ROW%%": share_row_html(L["title"], page_url(lang), L["share_lbl"]),
        "%%MAP_DATA%%": json.dumps(map_data(episodes, lang, today), ensure_ascii=False),
        "%%DATA%%": json.dumps([episode_view(e, lang) for e in episodes], ensure_ascii=False),
        "%%STRINGS%%": json.dumps(strings, ensure_ascii=False),
        "%%CHIPS%%": json.dumps(chips, ensure_ascii=False),
    }
    for k, v in repl.items():
        html = html.replace(k, v)
    return html


DETAIL_TEMPLATE = r"""<!DOCTYPE html>
<html lang="%%HTML_LANG%%">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
%%GA_TAG%%
%%FAVICON%%
<title>%%TITLE%%</title>
<meta name="description" content="%%DESC%%">
<link rel="canonical" href="%%CANONICAL%%">
%%HREFLANG%%
<meta property="og:title" content="%%TITLE%%">
<meta property="og:description" content="%%DESC%%">
<meta property="og:type" content="website">
<meta property="og:url" content="%%CANONICAL%%">
<meta property="og:site_name" content="%%SITE_NAME%%">
<meta property="og:locale" content="%%OG_LOCALE%%">
<meta property="og:image" content="%%OG_IMAGE%%">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="%%TITLE%%">
<meta name="twitter:description" content="%%DESC%%">
<meta name="twitter:image" content="%%OG_IMAGE%%">
<script type="application/ld+json">
%%JSONLD%%
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@700;800&family=Zen+Kaku+Gothic+New:wght@700;900&display=swap" rel="stylesheet">
<style>
  :root{
    --bg:#04060f; --bg2:#081026; --panel:#0d173a; --panel2:#080f26;
    --text:#f2f0e6; --muted:#a9b2cf; --line2:#2c3d78;
    --yellow:#ffd23f; --red:#ff4136; --cyan:#2fc4ff;
    --live:#2fe07c; --soon:#ffb02e; --making:#2fc4ff;
    --display:"Zen Kaku Gothic New","Hiragino Kaku Gothic ProN","Hiragino Sans","Noto Sans JP","Yu Gothic",sans-serif;
    --pop:"M PLUS Rounded 1c","Hiragino Maru Gothic ProN","Hiragino Sans","Noto Sans JP","Yu Gothic",sans-serif;
  }
  *{box-sizing:border-box; margin:0; padding:0;}
  body{
    background:
      radial-gradient(rgba(130,160,255,.07) 1.2px, transparent 1.4px),
      linear-gradient(180deg,var(--bg) 0%,var(--bg2) 55%,var(--bg) 100%);
    background-size:22px 22px, 100% 100%;
    color:var(--text); font-family:"Hiragino Kaku Gothic ProN","Hiragino Sans",
    "Noto Sans JP","Yu Gothic UI","Yu Gothic",Meiryo,sans-serif; line-height:1.6;
    overflow-x:hidden;}
  a{color:inherit;}
  ::selection{background:var(--yellow); color:#191100;}
  .lang-dd{position:absolute; top:14px; right:14px; z-index:5; display:inline-block;}
  .lang-dd select{appearance:none; -webkit-appearance:none; font-family:var(--pop);
    font-weight:800; font-size:.82rem; letter-spacing:.06em; height:38px; line-height:1;
    padding:0 29px 0 12px; border:3px solid #000; border-radius:9px;
    background:var(--yellow); color:#191100; box-shadow:3px 3px 0 #000; cursor:pointer;}
  .lang-dd::after{content:"\25BE"; position:absolute; right:10px; top:50%;
    transform:translateY(-52%); font-size:.75rem; font-weight:900; color:#191100;
    pointer-events:none;}
  .topbar{position:relative; max-width:880px; margin:0 auto; padding:20px 16px 4px;}
  .logo{display:inline-block; font-family:var(--pop); font-size:.78rem; font-weight:800;
    letter-spacing:.28em; color:#fff; background:linear-gradient(180deg,#ff5a3c,#e8232a);
    border:3px solid #000; border-radius:8px; box-shadow:4px 4px 0 #000;
    padding:5px 13px 5px 16px; transform:rotate(-2.5deg); text-decoration:none;}
  main{max-width:880px; margin:0 auto; padding:22px 16px 60px;}
  .panel{position:relative; background:linear-gradient(180deg,var(--panel),var(--panel2));
    border:3px solid var(--line2); border-radius:14px; overflow:hidden;
    box-shadow:8px 8px 0 rgba(0,0,0,.55);}
  .media{position:relative;}
  .thumb{display:block; width:100%; aspect-ratio:16/9; object-fit:cover; background:#05070f;}
  .thumb-ph{aspect-ratio:16/9; display:flex; align-items:center; justify-content:center;
    background:
      radial-gradient(rgba(47,196,255,.16) 1.6px, transparent 1.8px),
      radial-gradient(ellipse at 50% 120%, rgba(47,196,255,.18), transparent 70%), #060b1e;
    background-size:15px 15px, 100% 100%;
    font-family:var(--display); font-size:3.4rem; font-weight:900; letter-spacing:.12em;
    color:transparent; -webkit-text-stroke:2px var(--yellow);}
  .sticker{position:absolute; top:12px; left:12px; z-index:2; font-family:var(--pop);
    font-size:.9rem; font-weight:800; letter-spacing:.08em; color:#191100;
    background:var(--yellow); border:2.5px solid #000; border-radius:6px;
    box-shadow:3px 3px 0 #000; padding:4px 12px; transform:rotate(-5deg);}
  .body{padding:20px 22px 24px;}
  h1{font-family:var(--display); font-size:clamp(1.7rem,5.4vw,2.6rem); font-weight:900;
    line-height:1.3; margin-bottom:10px;}
  .cat{display:inline-block; font-size:.78rem; font-weight:800; color:var(--yellow);
    border:2px solid rgba(255,210,63,.55); padding:2px 11px; border-radius:6px;}
  .badges{display:flex; gap:7px; flex-wrap:wrap; margin:14px 0 4px;}
  .badge{font-family:var(--pop); font-size:.78rem; font-weight:800; padding:4px 12px;
    border-radius:6px; letter-spacing:.04em; border:2px solid #000; box-shadow:2px 2px 0 #000;}
  .b-live{background:var(--live); color:#04140a;}
  .b-soon{background:var(--soon); color:#1d1200;}
  .b-making{background:var(--making); color:#03141d;}
  .b-early{background:var(--red); color:#fff; transform:rotate(-2deg);}
  .daterow{font-family:var(--pop); font-size:.9rem; font-weight:800; color:var(--muted); margin-top:8px;}
  .daterow b{color:var(--text);}
  .hook{font-size:1.02rem; color:var(--text); margin-top:14px; line-height:1.8;}
  .hook.teaser{color:var(--muted);}
  .desc-body{margin-top:16px; font-size:.98rem; line-height:1.95; color:#dfe5f7;}
  .desc-body h2{font-family:var(--display); font-size:1.05rem; font-weight:900; color:var(--yellow); margin-bottom:8px;}
  /* ===== 図鑑スペック（公開中のみ表示） ===== */
  .spec{margin-top:20px; background:var(--panel2); border:3px solid #000;
    border-top:8px solid var(--cyan); border-radius:10px; box-shadow:5px 5px 0 rgba(0,0,0,.5);
    padding:14px 16px 15px;}
  .spec-title{font-family:var(--display); font-weight:900; font-size:1.02rem;
    letter-spacing:.08em; color:var(--cyan); margin-bottom:11px;}
  .spec-row{display:flex; align-items:center; gap:11px; margin-top:9px;}
  .spec-lbl{flex:0 0 4.6em; font-family:var(--pop); font-size:.8rem; font-weight:800; color:var(--muted);}
  .spec-bar{flex:1; height:15px; background:#05070f; border:2px solid #000; border-radius:6px; overflow:hidden;}
  .spec-fill{height:100%; border-radius:3px;}
  .spec-fill.len{background:linear-gradient(90deg,#1d7fb8,var(--cyan));}
  .spec-fill.wgt{background:linear-gradient(90deg,#7a5af8,#b18cff);}
  .spec-fill.dgr{background:linear-gradient(90deg,#ff9a1f,var(--red));}
  .spec-val{flex:0 0 auto; min-width:5.2em; text-align:right; font-family:var(--display);
    font-weight:900; font-size:.98rem;}
  .spec-status{display:inline-block; margin-left:2px; font-family:var(--pop); font-size:.85rem;
    font-weight:800; color:#191100; background:var(--yellow); border:2px solid #000;
    border-radius:6px; box-shadow:2px 2px 0 #000; padding:2px 11px;}
  /* ===== シェアボタン ===== */
  .share-row{display:flex; gap:9px; align-items:center; flex-wrap:wrap; margin-top:20px;}
  .share-row .share-lbl{font-family:var(--pop); font-size:.8rem; font-weight:800;
    color:var(--muted); letter-spacing:.1em;}
  .share-btn{display:inline-flex; align-items:center; justify-content:center; min-height:42px;
    padding:8px 18px; border-radius:9px; border:2.5px solid #000; box-shadow:3px 3px 0 #000;
    font-family:var(--pop); font-weight:800; font-size:.85rem; text-decoration:none; color:#fff;}
  .share-btn:active{transform:translate(2px,2px); box-shadow:1px 1px 0 #000;}
  .share-x{background:#000; border-color:#3a3f4d;}
  .share-threads{background:#1c1c22;}
  .share-line{background:#06c755; color:#06330f;}
  .btn{display:inline-block; font-family:var(--pop); padding:13px 28px; border-radius:12px;
    font-weight:800; text-decoration:none; font-size:1rem; border:3px solid #000;
    box-shadow:6px 6px 0 rgba(0,0,0,.65); transition:transform .12s, box-shadow .12s;
    margin-top:22px; background:linear-gradient(180deg,#ff5a3c,#e8232a); color:#fff;
    transform:rotate(-1.2deg);}
  .btn:hover{transform:rotate(0deg) translateY(-2px);}
  .btn:active{transform:translate(3px,3px); box-shadow:3px 3px 0 rgba(0,0,0,.65);}
  .nav{display:flex; gap:12px; justify-content:space-between; align-items:stretch;
    margin-top:26px; flex-wrap:wrap;}
  .nav a{flex:1 1 0; min-width:140px; text-align:center; font-family:var(--pop);
    font-weight:800; font-size:.88rem; text-decoration:none; padding:11px 10px;
    border-radius:10px; border:3px solid var(--line2); background:var(--panel2);
    color:var(--muted); box-shadow:5px 5px 0 rgba(0,0,0,.5);}
  .nav a:hover{color:var(--text); border-color:var(--yellow);}
  .nav a small{display:block; font-size:.74rem; color:var(--cyan); margin-top:2px;}
  .nav .spacer{flex:1 1 0; min-width:140px;}
  footer{border-top:4px solid var(--yellow); background:#05070f;
    padding:26px 16px 38px; text-align:center; color:var(--muted); font-size:.85rem;}
  footer a{color:var(--cyan); text-decoration:none; font-weight:700;}
  footer .links{display:flex; gap:22px; justify-content:center; flex-wrap:wrap; margin-bottom:10px;}
  @media (max-width:640px){
    .lang-dd{top:10px; right:10px;}
    .lang-dd select{height:34px; font-size:.72rem; padding:0 23px 0 9px;
      border-width:2.5px; box-shadow:2.5px 2.5px 0 #000;}
    .lang-dd::after{right:8px; font-size:.68rem;}
    .thumb-ph{font-size:2.2rem; -webkit-text-stroke:1.5px var(--yellow);}
    .body{padding:16px 15px 20px;}
    .nav a,.nav .spacer{min-width:110px;}
  }
</style>
</head>
<body>
%%LANG_SWITCH%%
<div class="topbar"><a class="logo" href="%%TOP_HREF%%">WORLD CREATURE ZUKAN</a></div>
<main>
  <article class="panel">
    <div class="media">%%MEDIA%%<div class="sticker">%%NO%%</div></div>
    <div class="body">
      <h1>%%NAME%%</h1>
      <span class="cat">%%CATEGORY%%</span>
      <div class="badges">%%BADGES%%</div>
      %%DATEROW%%
      <p class="hook%%TEASER_CLS%%">%%HOOK%%</p>
      %%DESC_BODY%%
      %%SPEC%%
      %%WATCH%%
      %%SHARE%%
    </div>
  </article>
  <nav class="nav">%%NAV%%</nav>
</main>
<footer>
  <div class="links">
    <a href="%%TOP_HREF%%">%%SITE_NAME%%</a>
    <a href="https://www.youtube.com/@world_creature_zukan" target="_blank" rel="noopener">%%FOOT_YT%%</a>
    <a href="../about.html">%%FOOT_ABOUT%%</a>
    <a href="%%PRIVACY_HREF%%">%%FOOT_PRIVACY%%</a>
  </div>
  <div>© %%SITE_NAME%%</div>
</footer>
%%TOTOP%%</body>
</html>
"""


def detail_filename(no, lang):
    return f"{no:03d}{DETAIL_SUFFIX[lang]}.html"


def detail_url(no, lang):
    return f"{SITE}/creature/{detail_filename(no, lang)}"


def fmt_date_full(d, lang):
    if not d:
        return ""
    y, m, dd = (int(x) for x in d.split("-"))
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    if lang == "en":
        return f"{months[m - 1]} {dd}, {y}"
    if lang == "ko":
        return f"{y}년 {m}월 {dd}일"
    return f"{y}年{m}月{dd}日"


def fmt_length(m):
    """体長（m）を読みやすい単位に整形する。"""
    if m >= 1:
        return f"{m:g}m"
    if m >= 0.01:
        return f"{m * 100:g}cm"
    return f"{m * 1000:g}mm"


def fmt_weight(kg):
    """体重（kg）を読みやすい単位に整形する。"""
    if kg >= 1000:
        return f"{kg / 1000:g}t"
    if kg >= 1:
        return f"{kg:g}kg"
    if kg >= 0.001:
        return f"{kg * 1000:g}g"
    return f"{kg * 1e6:g}mg"


def bar_pct(value, ref_max, scale):
    """対数スケールでバーの幅（%）を出す。value/ref_max は同じ単位、scale は最小単位への換算。"""
    import math
    v = math.log10(value * scale + 1)
    r = math.log10(ref_max * scale + 1)
    return max(3, min(100, round(100 * v / r)))


def build_spec_html(e, lang):
    """図鑑スペック欄（公開中ページ専用）。stats が無い話では空文字を返す。"""
    st = e.get("stats")
    if not st:
        return ""
    D = DETAIL_STRINGS[lang]
    esc = lambda s: html_lib.escape(str(s or ""), quote=True)

    def row(label, cls, pct, val):
        return (f'<div class="spec-row"><span class="spec-lbl">{esc(label)}</span>'
                f'<div class="spec-bar"><div class="spec-fill {cls}" style="width:{pct}%"></div></div>'
                f'<span class="spec-val">{esc(val)}</span></div>')

    rows = ""
    if st.get("length_m") is not None:
        rows += row(D["spec_length"], "len", bar_pct(st["length_m"], 30, 1000),
                    fmt_length(st["length_m"]))
    if st.get("weight_kg") is not None:
        rows += row(D["spec_weight"], "wgt", bar_pct(st["weight_kg"], 100000, 1e6),
                    fmt_weight(st["weight_kg"]))
    rows += row(D["spec_danger"], "dgr", max(3, min(100, st["danger"])),
                f'{st["danger"]} / 100')
    status_lbl = STAT_STATUS.get(st["status"], {}).get(lang, st["status"])
    rows += (f'<div class="spec-row"><span class="spec-lbl">{esc(D["spec_status"])}</span>'
             f'<span class="spec-status">{esc(status_lbl)}</span></div>')
    return (f'<div class="spec"><div class="spec-title">{esc(D["spec_title"])}</div>'
            f'{rows}</div>')


def build_detail_jsonld(e, lang, live):
    L = LANGS[lang]
    url = detail_url(e["no"], lang)
    if live and e.get("youtube_url"):
        video = {
            "@type": "VideoObject",
            "name": name_of(e, lang),
            "description": (e.get("description_ja") if lang == "ja" else None) or hook_of(e, lang) or L["desc"],
            "thumbnailUrl": f"https://i.ytimg.com/vi/{e['youtube_url'].split('/')[-1]}/hqdefault.jpg",
            "url": e["youtube_url"],
        }
        if e.get("date"):
            video["uploadDate"] = e["date"]
        data = {
            "@context": "https://schema.org",
            "@type": "ItemPage",
            "name": f"{name_of(e, lang)} | {L['site_name']}",
            "url": url,
            "inLanguage": lang,
            "isPartOf": {"@type": "WebSite", "name": L["site_name"], "url": page_url(lang)},
            "mainEntity": video,
        }
    elif live:
        data = {
            "@context": "https://schema.org",
            "@type": "ItemPage",
            "name": f"{name_of(e, lang)} | {L['site_name']}",
            "url": url,
            "inLanguage": lang,
            "isPartOf": {"@type": "WebSite", "name": L["site_name"], "url": page_url(lang)},
            "description": (e.get("description_ja") if lang == "ja" else None) or hook_of(e, lang) or L["desc"],
        }
    else:
        # 未公開分は本名・フックを構造化データにも一切出さない
        data = {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": f"No.{e['no']:03d} | {L['site_name']}",
            "url": url,
            "inLanguage": lang,
            "isPartOf": {"@type": "WebSite", "name": L["site_name"], "url": page_url(lang)},
        }
    return json.dumps(data, ensure_ascii=False, indent=1)


def build_detail_page(e, lang, today, prev_e, next_e):
    L = LANGS[lang]
    D = DETAIL_STRINGS[lang]
    J = L["js"]
    live = is_live(e, today)
    no3 = f"{e['no']:03d}"
    esc = lambda s: html_lib.escape(str(s or ""), quote=True)

    if live:
        disp_name = name_of(e, lang)
        title = f"{disp_name} | No.{no3} | {L['site_name']}"
        desc_body = e.get("description_ja") if lang == "ja" else ""
        desc = (desc_body[:120] if desc_body else hook_of(e, lang)) or L["desc"]
        if e.get("youtube_url"):
            og_image = f"https://i.ytimg.com/vi/{e['youtube_url'].split('/')[-1]}/hqdefault.jpg"
            media = (f'<img class="thumb" src="{og_image}" alt="{esc(disp_name)}">')
            watch = (f'<a class="btn" href="{e["youtube_url"]}" target="_blank" '
                     f'rel="noopener">{esc(D["watch"])}</a>')
        else:
            og_image = OG_IMAGE
            media = f'<div class="thumb-ph">{esc(disp_name)}</div>'
            watch = ""
        hook_html = esc(hook_of(e, lang))
        teaser_cls = ""
        badges = f'<span class="badge b-live">{esc(J["badge_live"])}</span>'
    else:
        disp_name = "？？？"
        title = f"？？？ | No.{no3} | {L['site_name']}"
        desc = J["teaser"]
        og_image = OG_IMAGE
        media = '<div class="thumb-ph">？？？</div>'
        hook_html = esc(J["teaser"])
        desc_body = ""
        teaser_cls = " teaser"
        watch = ""
        if e["status"] == "in_production":
            btxt = J["badge_making"]
            if e.get("date"):
                btxt += J["making_suffix"].replace("{d}", fmt_date(e["date"], J))
            badges = f'<span class="badge b-making">{esc(btxt)}</span>'
        else:
            btxt = J["soon_fmt"].replace("{d}", fmt_date(e["date"], J)) if e.get("date") else J["teaser"]
            badges = f'<span class="badge b-soon">{esc(btxt)}</span>'
    if e["no"] == 298:
        badges += f'<span class="badge b-early">{esc(J["badge_early"])}</span>'

    # スペック欄とシェアボタンは公開中のみ（未公開は数字も正体のヒントになるため出さない）
    if live:
        spec_html = build_spec_html(e, lang)
        share_html = share_row_html(title, detail_url(e["no"], lang), D["share"])
    else:
        spec_html = ""
        share_html = ""

    daterow = ""
    if e.get("date"):
        daterow = (f'<div class="daterow">{esc(D["date"])}：<b>'
                   f'{esc(fmt_date_full(e["date"], lang))}</b></div>')

    hreflang = "\n".join(
        f'<link rel="alternate" hreflang="{l}" href="{detail_url(e["no"], l)}">'
        for l in LANG_ORDER)
    hreflang += (f'\n<link rel="alternate" hreflang="x-default" '
                 f'href="{detail_url(e["no"], "ja")}">')
    switcher = lang_select_html(lang, lambda l: detail_filename(e["no"], l))

    def nav_link(target, label):
        if target is None:
            return '<span class="spacer"></span>'
        t_live = is_live(target, today)
        t_name = name_of(target, lang) if t_live else "？？？"
        return (f'<a href="{detail_filename(target["no"], lang)}">{esc(label)}'
                f'<small>No.{target["no"]:03d} {esc(t_name)}</small></a>')

    nav = (nav_link(prev_e, D["prev"]) +
           f'<a href="../{LANG_FILE[lang]}">{esc(D["back"])}</a>' +
           nav_link(next_e, D["next"]))

    html = DETAIL_TEMPLATE
    repl = {
        "%%GA_TAG%%": GA_SNIPPET + "\n" + ADSENSE_SNIPPET,
        "%%TOTOP%%": TO_TOP_HTML,
        "%%FAVICON%%": favicon_links("../"),
        "%%HTML_LANG%%": lang,
        "%%TITLE%%": esc(title),
        "%%DESC%%": esc(desc),
        "%%CANONICAL%%": detail_url(e["no"], lang),
        "%%HREFLANG%%": hreflang,
        "%%OG_LOCALE%%": OG_LOCALE[lang],
        "%%OG_IMAGE%%": og_image,
        "%%SITE_NAME%%": esc(L["site_name"]),
        "%%JSONLD%%": build_detail_jsonld(e, lang, live),
        "%%LANG_SWITCH%%": switcher,
        "%%TOP_HREF%%": f"../{LANG_FILE[lang]}",
        "%%PRIVACY_HREF%%": "../privacy.html",
        "%%MEDIA%%": media,
        "%%NO%%": f"No.{no3}",
        "%%NAME%%": esc(disp_name),
        "%%CATEGORY%%": esc(translate_category(e["category"], lang)),
        "%%BADGES%%": badges,
        "%%DATEROW%%": daterow,
        "%%TEASER_CLS%%": teaser_cls,
        "%%HOOK%%": hook_html,
        "%%DESC_BODY%%": (f'<section class="desc-body"><h2>解説</h2><p>{esc(desc_body)}</p></section>' if desc_body else ""),
        "%%SPEC%%": spec_html,
        "%%WATCH%%": watch,
        "%%SHARE%%": share_html,
        "%%NAV%%": nav,
        "%%FOOT_YT%%": esc(L["foot_yt"]),
        "%%FOOT_PRIVACY%%": esc(L["foot_privacy"]),
        "%%FOOT_ABOUT%%": esc(L["foot_about"]),
    }
    for k, v in repl.items():
        html = html.replace(k, v)
    return html


def fmt_date(d, J):
    """LANGS[*]['js']['date_fmt'] 形式で日付を整形する（トップページJSと同一規則）。"""
    if not d:
        return ""
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    _, m, dd = (int(x) for x in d.split("-"))
    return (J["date_fmt"].replace("{m}", str(m)).replace("{d}", str(dd))
            .replace("{mon}", months[m - 1]))


def detail_targets(episodes):
    return sorted((e for e in episodes if e["status"] in DETAIL_STATUSES),
                  key=lambda e: e["no"])


def build_detail_pages(episodes, today):
    targets = detail_targets(episodes)
    outdir = os.path.join(HERE, "creature")
    os.makedirs(outdir, exist_ok=True)
    count = 0
    for i, e in enumerate(targets):
        prev_e = targets[i - 1] if i > 0 else None
        next_e = targets[i + 1] if i + 1 < len(targets) else None
        for lang in LANG_ORDER:
            html = build_detail_page(e, lang, today, prev_e, next_e)
            out = os.path.join(outdir, detail_filename(e["no"], lang))
            with open(out, "w", encoding="utf-8") as f:
                f.write(html)
            count += 1
    print(f"generated {count} detail pages in {outdir} "
          f"({len(targets)} episodes x {len(LANG_ORDER)} langs)")
    return targets


VS_TEMPLATE = r"""<!DOCTYPE html>
<html lang="%%HTML_LANG%%">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
%%GA_TAG%%
%%FAVICON%%
<title>%%TITLE%%</title>
<meta name="description" content="%%DESC%%">
<link rel="canonical" href="%%CANONICAL%%">
%%HREFLANG%%
<meta property="og:title" content="%%TITLE%%">
<meta property="og:description" content="%%DESC%%">
<meta property="og:type" content="website">
<meta property="og:url" content="%%CANONICAL%%">
<meta property="og:site_name" content="%%SITE_NAME%%">
<meta property="og:locale" content="%%OG_LOCALE%%">
<meta property="og:image" content="%%OG_IMAGE%%">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="%%TITLE%%">
<meta name="twitter:description" content="%%DESC%%">
<meta name="twitter:image" content="%%OG_IMAGE%%">
<script type="application/ld+json">
%%JSONLD%%
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@700;800&family=Zen+Kaku+Gothic+New:wght@700;900&display=swap" rel="stylesheet">
<style>
  :root{
    --bg:#04060f; --bg2:#081026; --panel:#0d173a; --panel2:#080f26;
    --text:#f2f0e6; --muted:#a9b2cf; --line2:#2c3d78;
    --yellow:#ffd23f; --red:#ff4136; --cyan:#2fc4ff;
    --display:"Zen Kaku Gothic New","Hiragino Kaku Gothic ProN","Hiragino Sans","Noto Sans JP","Yu Gothic",sans-serif;
    --pop:"M PLUS Rounded 1c","Hiragino Maru Gothic ProN","Hiragino Sans","Noto Sans JP","Yu Gothic",sans-serif;
  }
  *{box-sizing:border-box; margin:0; padding:0;}
  body{
    background:
      radial-gradient(rgba(130,160,255,.07) 1.2px, transparent 1.4px),
      linear-gradient(180deg,var(--bg) 0%,var(--bg2) 55%,var(--bg) 100%);
    background-size:22px 22px, 100% 100%;
    color:var(--text); font-family:"Hiragino Kaku Gothic ProN","Hiragino Sans",
    "Noto Sans JP","Yu Gothic UI","Yu Gothic",Meiryo,sans-serif; line-height:1.6;
    overflow-x:hidden;}
  a{color:inherit;}
  ::selection{background:var(--yellow); color:#191100;}
  .lang-dd{position:absolute; top:14px; right:14px; z-index:5; display:inline-block;}
  .lang-dd select{appearance:none; -webkit-appearance:none; font-family:var(--pop);
    font-weight:800; font-size:.82rem; letter-spacing:.06em; height:38px; line-height:1;
    padding:0 29px 0 12px; border:3px solid #000; border-radius:9px;
    background:var(--yellow); color:#191100; box-shadow:3px 3px 0 #000; cursor:pointer;}
  .lang-dd::after{content:"\25BE"; position:absolute; right:10px; top:50%;
    transform:translateY(-52%); font-size:.75rem; font-weight:900; color:#191100;
    pointer-events:none;}
  .topbar{position:relative; max-width:880px; margin:0 auto; padding:20px 16px 4px;}
  .logo{display:inline-block; font-family:var(--pop); font-size:.78rem; font-weight:800;
    letter-spacing:.28em; color:#fff; background:linear-gradient(180deg,#ff5a3c,#e8232a);
    border:3px solid #000; border-radius:8px; box-shadow:4px 4px 0 #000;
    padding:5px 13px 5px 16px; transform:rotate(-2.5deg); text-decoration:none;}
  main{max-width:880px; margin:0 auto; padding:22px 16px 60px;}
  h1{font-family:var(--display); font-size:clamp(1.7rem,6vw,2.7rem); font-weight:900;
    line-height:1.25; text-align:center; margin:8px 0 4px;
    background:linear-gradient(180deg,#fff8d0 0%,#ffd23f 40%,#ff9a1f 75%,#e83a12 100%);
    -webkit-background-clip:text; background-clip:text; color:transparent;
    -webkit-text-stroke:1.5px #140a00;
    filter:drop-shadow(3px 3px 0 rgba(0,0,0,.92));}
  .pick{text-align:center; color:var(--muted); font-family:var(--pop); font-weight:800; margin-bottom:18px;}
  .pickers{display:flex; gap:12px; align-items:stretch;}
  .picker{flex:1 1 0; min-width:0;}
  .picker select{width:100%; min-height:52px; padding:10px 12px; border-radius:10px;
    border:3px solid #000; box-shadow:4px 4px 0 rgba(0,0,0,.55); background:var(--panel);
    color:var(--text); font-family:var(--pop); font-weight:800; font-size:1rem; outline:none;}
  .picker select:focus{border-color:var(--yellow);}
  .vs-mark{align-self:center; flex:0 0 auto; font-family:var(--display); font-weight:900;
    font-size:1.5rem; color:#191100; background:var(--red); border:3px solid #000;
    border-radius:50%; width:56px; height:56px; display:flex; align-items:center;
    justify-content:center; box-shadow:4px 4px 0 #000; transform:rotate(-6deg);
    color:#fff;}
  .random-row{text-align:center; margin-top:16px;}
  .gacha-btn{font-family:var(--pop); font-weight:800; font-size:.95rem; padding:11px 24px;
    min-height:48px; border-radius:11px; border:3px solid #000; cursor:pointer;
    background:linear-gradient(180deg,#ff5a3c,#e8232a); color:#fff;
    box-shadow:5px 5px 0 #000; transition:transform .12s, box-shadow .12s;}
  .gacha-btn:active{transform:translate(2px,2px); box-shadow:2px 2px 0 #000;}
  .arena{margin-top:24px; background:linear-gradient(180deg,var(--panel),var(--panel2));
    border:3px solid var(--line2); border-radius:14px; box-shadow:8px 8px 0 rgba(0,0,0,.55);
    padding:18px 18px 20px;}
  .fighters{display:flex; gap:16px;}
  .fighter{flex:1 1 0; min-width:0; text-align:center;}
  .fighter .f-thumb{display:block; width:100%; aspect-ratio:16/9; object-fit:cover;
    border-radius:9px; border:2.5px solid #000; background:#05070f;}
  .fighter .f-no{display:inline-block; font-family:var(--pop); font-size:.72rem; font-weight:800;
    letter-spacing:.08em; color:#191100; background:var(--yellow); border:2px solid #000;
    border-radius:5px; box-shadow:2px 2px 0 #000; padding:2px 9px; transform:rotate(-4deg);
    margin-top:10px;}
  .fighter .f-name{font-size:1.2rem; font-weight:900; line-height:1.35; margin-top:6px;
    overflow-wrap:anywhere;}
  .fighter .f-cat{display:inline-block; font-size:.7rem; font-weight:800; color:var(--yellow);
    border:2px solid rgba(255,210,63,.55); padding:1px 8px; border-radius:6px; margin-top:5px;}
  .fighter .f-region{color:var(--cyan); font-size:.82rem; font-weight:700; margin-top:6px;}
  .fighter .f-link{display:inline-block; margin-top:9px; font-family:var(--pop); font-weight:800;
    font-size:.82rem; color:var(--cyan); text-decoration:none; border:2.5px solid #000;
    background:var(--panel2); border-radius:8px; box-shadow:3px 3px 0 #000; padding:7px 14px;}
  .cmp{margin-top:20px;}
  .cmp-row{margin-top:15px;}
  .cmp-head{display:flex; align-items:baseline; gap:8px;}
  .cmp-val{flex:1 1 0; font-family:var(--display); font-weight:900; font-size:1.05rem; min-width:0;}
  .cmp-val.b{text-align:right;}
  .cmp-val.win{color:var(--yellow); text-shadow:2px 2px 0 #000;}
  .win-tag{display:inline-block; font-family:var(--pop); font-size:.74rem; font-weight:800;
    letter-spacing:.08em; color:#191100; background:var(--yellow); border:2px solid #000;
    border-radius:5px; box-shadow:2px 2px 0 #000; padding:2px 8px; transform:rotate(-4deg);
    margin:0 4px; vertical-align:middle; text-shadow:none; -webkit-text-stroke:0;
    -webkit-text-stroke-width:0; line-height:1.25; white-space:nowrap;}
  .cmp-lbl{flex:0 0 auto; font-family:var(--pop); font-weight:800; font-size:.85rem;
    color:var(--muted); letter-spacing:.08em;}
  .cmp-bars{display:flex; gap:8px; margin-top:6px;}
  .cmp-bar{flex:1 1 0; height:16px; background:#05070f; border:2px solid #000; border-radius:6px; overflow:hidden;}
  .cmp-bar.a{display:flex; justify-content:flex-end;}
  .cmp-fill{height:100%;}
  .cmp-fill.a{background:linear-gradient(90deg,#1d7fb8,var(--cyan));}
  .cmp-fill.b{background:linear-gradient(90deg,#ff9a1f,var(--red));}
  .cmp-fill.win{filter:brightness(1.25);}
  .nav{margin-top:26px; text-align:center;}
  .nav a{display:inline-block; font-family:var(--pop); font-weight:800; font-size:.9rem;
    text-decoration:none; padding:11px 22px; border-radius:10px; border:3px solid var(--line2);
    background:var(--panel2); color:var(--muted); box-shadow:5px 5px 0 rgba(0,0,0,.5);}
  .nav a:hover{color:var(--text); border-color:var(--yellow);}
  footer{border-top:4px solid var(--yellow); background:#05070f;
    padding:26px 16px 38px; text-align:center; color:var(--muted); font-size:.85rem;}
  footer a{color:var(--cyan); text-decoration:none; font-weight:700;}
  footer .links{display:flex; gap:22px; justify-content:center; flex-wrap:wrap; margin-bottom:10px;}
  @media (max-width:640px){
    .lang-dd{top:10px; right:10px;}
    .lang-dd select{height:34px; font-size:.72rem; padding:0 23px 0 9px;
      border-width:2.5px; box-shadow:2.5px 2.5px 0 #000;}
    .lang-dd::after{right:8px; font-size:.68rem;}
    .vs-mark{width:44px; height:44px; font-size:1.1rem;}
    .fighter .f-name{font-size:1rem;}
    .cmp-val{font-size:.92rem;}
    .arena{padding:14px 12px 16px;}
  }
</style>
</head>
<body>
%%LANG_SWITCH%%
<div class="topbar"><a class="logo" href="%%TOP_HREF%%">WORLD CREATURE ZUKAN</a></div>
<main>
  <h1>%%V_TITLE%%</h1>
  <p class="pick">%%V_PICK%%</p>
  <div class="pickers">
    <div class="picker"><select id="selA" aria-label="Creature A"></select></div>
    <div class="vs-mark">VS</div>
    <div class="picker"><select id="selB" aria-label="Creature B"></select></div>
  </div>
  <div class="random-row"><button type="button" class="gacha-btn" id="randomBtn">%%V_RANDOM%%</button></div>
  <div class="arena" id="arena"></div>
  <nav class="nav"><a href="%%TOP_HREF%%">%%BACK%%</a></nav>
</main>
<footer>
  <div class="links">
    <a href="%%TOP_HREF%%">%%SITE_NAME%%</a>
    <a href="https://www.youtube.com/@world_creature_zukan" target="_blank" rel="noopener">%%FOOT_YT%%</a>
    <a href="about.html">%%FOOT_ABOUT%%</a>
    <a href="privacy.html">%%FOOT_PRIVACY%%</a>
  </div>
  <div>© %%SITE_NAME%%</div>
</footer>
<script>
const VS_DATA = %%VS_DATA%%;
const V = %%V_STRINGS%%;
const DETAIL_SUFFIX = "%%DETAIL_SUFFIX%%";
function esc(s){ return String(s||"").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
function ytId(url){ return url ? url.split("/").pop() : ""; }
function trimNum(x){ return String(Math.round(x * 100) / 100); }
function fmtLength(m){
  if (m >= 1) return trimNum(m) + "m";
  if (m >= 0.01) return trimNum(m * 100) + "cm";
  return trimNum(m * 1000) + "mm";
}
function fmtWeight(kg){
  if (kg >= 1000) return trimNum(kg / 1000) + "t";
  if (kg >= 1) return trimNum(kg) + "kg";
  if (kg >= 0.001) return trimNum(kg * 1000) + "g";
  return trimNum(kg * 1e6) + "mg";
}
function relPct(va, vb, scale){
  const xa = scale ? Math.log10(va * scale + 1) : va;
  const xb = scale ? Math.log10(vb * scale + 1) : vb;
  const m = Math.max(xa, xb) || 1;
  return [Math.max(4, Math.round(100 * xa / m)), Math.max(4, Math.round(100 * xb / m))];
}
const BY_NO = {};
VS_DATA.forEach(c => { BY_NO[c.no] = c; });
const selA = document.getElementById("selA");
const selB = document.getElementById("selB");
VS_DATA.forEach(c => {
  const label = "No." + String(c.no).padStart(3, "0") + " " + c.name;
  selA.add(new Option(label, c.no));
  selB.add(new Option(label, c.no));
});
function fighterHtml(c){
  let h = '<div class="fighter">';
  h += '<img class="f-thumb" loading="lazy" src="https://i.ytimg.com/vi/' + ytId(c.youtube_url) + '/hqdefault.jpg" alt="' + esc(c.name) + '">';
  h += '<span class="f-no">No.' + String(c.no).padStart(3, "0") + '</span>';
  h += '<div class="f-name">' + esc(c.name) + '</div>';
  h += '<span class="f-cat">' + esc(c.category) + '</span>';
  if (c.region) h += '<div class="f-region">📍 ' + esc(V.region) + '：' + esc(c.region) + '</div>';
  h += '<a class="f-link" href="creature/' + String(c.no).padStart(3, "0") + DETAIL_SUFFIX + '.html">' + esc(V.detail) + '</a>';
  h += '</div>';
  return h;
}
function cmpRow(label, a, b, fmt, scale){
  const p = relPct(a, b, scale);
  const wa = a > b, wb = b > a;
  let h = '<div class="cmp-row"><div class="cmp-head">';
  h += '<span class="cmp-val a' + (wa ? " win" : "") + '">' + (wa ? '<span class="win-tag">' + esc(V.win) + '</span>' : "") + esc(fmt(a)) + '</span>';
  h += '<span class="cmp-lbl">' + esc(label) + '</span>';
  h += '<span class="cmp-val b' + (wb ? " win" : "") + '">' + esc(fmt(b)) + (wb ? '<span class="win-tag">' + esc(V.win) + '</span>' : "") + '</span>';
  h += '</div><div class="cmp-bars">';
  h += '<div class="cmp-bar a"><div class="cmp-fill a' + (wa ? " win" : "") + '" style="width:' + p[0] + '%"></div></div>';
  h += '<div class="cmp-bar"><div class="cmp-fill b' + (wb ? " win" : "") + '" style="width:' + p[1] + '%"></div></div>';
  h += '</div></div>';
  return h;
}
function renderVs(){
  const a = BY_NO[selA.value], b = BY_NO[selB.value];
  const box = document.getElementById("arena");
  if (!a || !b){ box.innerHTML = ""; return; }
  let h = '<div class="fighters">' + fighterHtml(a) + fighterHtml(b) + '</div>';
  h += '<div class="cmp">';
  if (a.length_m != null && b.length_m != null) h += cmpRow(V.length, a.length_m, b.length_m, fmtLength, 1000);
  if (a.weight_kg != null && b.weight_kg != null) h += cmpRow(V.weight, a.weight_kg, b.weight_kg, fmtWeight, 1e6);
  h += cmpRow(V.danger, a.danger, b.danger, v => v + " / 100", 0);
  h += '</div>';
  box.innerHTML = h;
}
selA.addEventListener("change", renderVs);
selB.addEventListener("change", renderVs);
document.getElementById("randomBtn").addEventListener("click", () => {
  if (VS_DATA.length < 2) return;
  let i = Math.floor(Math.random() * VS_DATA.length);
  let j = i;
  while (j === i) j = Math.floor(Math.random() * VS_DATA.length);
  selA.value = VS_DATA[i].no;
  selB.value = VS_DATA[j].no;
  renderVs();
});
if (VS_DATA.length >= 2){
  selA.value = VS_DATA[0].no;
  selB.value = VS_DATA[1].no;
}
renderVs();
</script>
%%TOTOP%%</body>
</html>
"""


def vs_data(episodes, lang, today):
    """VS用データ。公開中（生成時点）の個別ページ対象のみに絞り、
    未公開の名前・スペック・地域は一切含めない。"""
    out = []
    for e in detail_targets(episodes):
        if not is_live(e, today) or not e.get("stats"):
            continue
        st = e["stats"]
        out.append({
            "no": e["no"],
            "name": name_of(e, lang),
            "category": translate_category(e["category"], lang),
            "region": region_of(e, lang),
            "youtube_url": e.get("youtube_url"),
            "length_m": st.get("length_m"),
            "weight_kg": st.get("weight_kg"),
            "danger": st["danger"],
        })
    return out


def build_vs_page(episodes, lang, today):
    L = LANGS[lang]
    V = VS_STRINGS[lang]
    esc = lambda s: html_lib.escape(str(s or ""), quote=True)
    hreflang = "\n".join(
        f'<link rel="alternate" hreflang="{l}" href="{vs_url(l)}">' for l in LANG_ORDER)
    hreflang += f'\n<link rel="alternate" hreflang="x-default" href="{vs_url("ja")}">'
    switcher = lang_select_html(lang, vs_filename)
    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": f"{V['title']} | {L['site_name']}",
        "url": vs_url(lang),
        "inLanguage": lang,
        "isPartOf": {"@type": "WebSite", "name": L["site_name"], "url": page_url(lang)},
    }, ensure_ascii=False, indent=1)
    html = VS_TEMPLATE
    repl = {
        "%%GA_TAG%%": GA_SNIPPET + "\n" + ADSENSE_SNIPPET,
        "%%TOTOP%%": TO_TOP_HTML,
        "%%FAVICON%%": favicon_links(""),
        "%%HTML_LANG%%": lang,
        "%%TITLE%%": esc(f"{V['title']} | {L['site_name']}"),
        "%%DESC%%": esc(L["desc"]),
        "%%CANONICAL%%": vs_url(lang),
        "%%HREFLANG%%": hreflang,
        "%%OG_LOCALE%%": OG_LOCALE[lang],
        "%%OG_IMAGE%%": OG_IMAGE,
        "%%SITE_NAME%%": esc(L["site_name"]),
        "%%JSONLD%%": jsonld,
        "%%LANG_SWITCH%%": switcher,
        "%%TOP_HREF%%": LANG_FILE[lang],
        "%%V_TITLE%%": esc(V["title"]),
        "%%V_PICK%%": esc(V["pick"]),
        "%%V_RANDOM%%": esc(V["random"]),
        "%%BACK%%": esc(DETAIL_STRINGS[lang]["back"]),
        "%%FOOT_YT%%": esc(L["foot_yt"]),
        "%%FOOT_PRIVACY%%": esc(L["foot_privacy"]),
        "%%FOOT_ABOUT%%": esc(L["foot_about"]),
        "%%DETAIL_SUFFIX%%": DETAIL_SUFFIX[lang],
        "%%VS_DATA%%": json.dumps(vs_data(episodes, lang, today), ensure_ascii=False),
        "%%V_STRINGS%%": json.dumps(V, ensure_ascii=False),
    }
    for k, v in repl.items():
        html = html.replace(k, v)
    return html


def build_about_page():
    """About／運営者ページ（AdSense再審査対応・2026-12-30追加）。"""
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
{GA_SNIPPET}
{ADSENSE_SNIPPET}
{favicon_links("")}
<title>このサイトについて | 世界クリーチャー図鑑</title>
<meta name="description" content="世界クリーチャー図鑑 公式サイトについて。YouTubeチャンネルの紹介、全300話の収録内容、図鑑の判定方針、運営者情報とお問い合わせ先を掲載しています。">
<link rel="canonical" href="{SITE}/about.html">
<meta property="og:title" content="このサイトについて | 世界クリーチャー図鑑">
<meta property="og:description" content="深海・古代・危険・UMA・伝説まで、本当にいる（かもしれない）生き物300体を記録と実測で解き明かす図鑑チャンネルの公式サイトです。">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}/about.html">
<meta property="og:image" content="{OG_IMAGE}">
<style>
  *{{box-sizing:border-box; margin:0; padding:0;}}
  body{{background:radial-gradient(rgba(130,160,255,.07) 1.2px, transparent 1.4px),
      linear-gradient(180deg,#04060f 0%,#081026 55%,#04060f 100%);
    background-size:22px 22px, 100% 100%; color:#f2f0e6; line-height:1.9;
    font-family:"Hiragino Kaku Gothic ProN","Hiragino Sans","Noto Sans JP","Yu Gothic UI","Yu Gothic",Meiryo,sans-serif;}}
  main{{max-width:820px; margin:0 auto; padding:48px 20px 70px;}}
  h1{{font-size:1.7rem; font-weight:900; margin-bottom:.4em;
    background:linear-gradient(92deg,#ffd23f,#ff9a1f,#ff4136);
    -webkit-background-clip:text; background-clip:text; color:transparent;}}
  h2{{font-size:1.08rem; font-weight:800; margin:1.8em 0 .5em; color:#ffd23f;}}
  p, li{{font-size:.94rem; color:#c9d2ee;}}
  ul{{padding-left:1.4em;}}
  a{{color:#2fc4ff;}}
  .back{{margin-top:3em; font-size:.9rem;}}
</style>
</head>
<body>
<main>
  <h1>このサイトについて</h1>
  <p>「世界クリーチャー図鑑」は、深海・古代・危険・UMA・伝説・オリジナルまで、本当にいる（かもしれない）生き物300体を、記録と実測で解き明かすYouTubeチャンネルです。当サイトはその公式サイトで、全300話の図鑑データ（各話の解説、体長・体重・危険度などのスペック、生息地マップ、VS比較）を収録しています。</p>

  <h2>図鑑の方針</h2>
  <ul>
    <li>実在する生き物を本体とし、深海・古代・危険な生き物を中心に扱います。</li>
    <li>伝説・UMAの題材は、実在との接点があるものに限り、「伝説」「UMA」と分類を明示して扱います。</li>
    <li>有名な数字や言い伝えは、そのまま断定せず、出典と実測を分けて判定します。諸説ある数値については、各動画の概要欄に参考資料を記載しています。</li>
    <li>最終回のNo.300は特例として、人間（ホモ・サピエンス）自身を図鑑の物差しで測っています。</li>
  </ul>

  <h2>コンテンツ</h2>
  <ul>
    <li><a href="index.html">図鑑トップ（全300体の一覧・検索・マップ）</a></li>
    <li><a href="vs.html">VS比較モード</a></li>
    <li><a href="{CHANNEL_URL}" target="_blank" rel="noopener">YouTubeチャンネル「世界クリーチャー図鑑」</a></li>
    <li><a href="{PLAYLIST_URL}" target="_blank" rel="noopener">本編プレイリスト（全300話）</a></li>
  </ul>
  <p>各クリーチャーの個別ページには、その話の解説文と動画へのリンクを掲載しています。英語・韓国語・中国語版のページも用意しています。</p>

  <h2>運営者情報</h2>
  <p>運営者：世界クリーチャー図鑑<br>
  当サイトおよびYouTubeチャンネル「世界クリーチャー図鑑」の運営者が、企画・制作・編集を行っています。個人名・住所等の個人情報は公開していません。</p>

  <h2>お問い合わせ</h2>
  <p>ご意見・ご感想、掲載内容に関するご指摘は、<a href="{CHANNEL_URL}" target="_blank" rel="noopener">YouTubeチャンネル</a>の各動画のコメント欄からお寄せください。内容を確認のうえ、必要に応じて訂正・追記を行います。</p>

  <h2>著作権・引用について</h2>
  <p>当サイトおよび動画で使用する写真・映像は、主にWikimedia Commons等のライセンス明示素材と、チャンネル制作のオリジナル素材です。各素材の出典・ライセンスは、各動画の概要欄に記載しています。当サイトの文章・図鑑データの無断転載はご遠慮ください。</p>

  <p class="back"><a href="index.html">← トップページに戻る</a>　<a href="privacy.html">プライバシーポリシー</a></p>
</main>
</body>
</html>
"""


def build_sitemap(episodes, today):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
             'xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for lang in LANG_ORDER:
        lines.append("  <url>")
        lines.append(f"    <loc>{page_url(lang)}</loc>")
        for l in LANG_ORDER:
            lines.append(f'    <xhtml:link rel="alternate" hreflang="{l}" href="{page_url(l)}"/>')
        lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{page_url("ja")}"/>')
        lines.append(f"    <lastmod>{today}</lastmod>")
        lines.append("  </url>")
    for lang in LANG_ORDER:
        lines.append("  <url>")
        lines.append(f"    <loc>{vs_url(lang)}</loc>")
        lines.append(f"    <lastmod>{today}</lastmod>")
        lines.append("  </url>")
    # 個別ページ分は hreflang を各ページ側の <link> で宣言しているため、
    # sitemap 側は <loc> のみにする（ファイルサイズ抑制）。
    for e in detail_targets(episodes):
        for lang in LANG_ORDER:
            lines.append("  <url>")
            lines.append(f"    <loc>{detail_url(e['no'], lang)}</loc>")
            lines.append(f"    <lastmod>{today}</lastmod>")
            lines.append("  </url>")
    for extra in ("about.html", "privacy.html"):
        lines.append("  <url>")
        lines.append(f"    <loc>{SITE}/{extra}</loc>")
        lines.append(f"    <lastmod>{today}</lastmod>")
        lines.append("  </url>")
    if False:
        lines.append("  <url>")
        lines.append(f"    <loc>{SITE}/privacy.html</loc>")
    lines.append(f"    <lastmod>{today}</lastmod>")
    lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def build_robots():
    return f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"


def main():
    with open(os.path.join(HERE, "episodes.json"), encoding="utf-8") as f:
        episodes = json.load(f)
    today = datetime.date.today().isoformat()
    for lang in LANG_ORDER:
        html = build_page(episodes, lang, today)
        out = os.path.join(HERE, LANG_FILE[lang])
        with open(out, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"generated {out} ({len(html)} bytes, lang={lang})")
    build_detail_pages(episodes, today)
    for lang in LANG_ORDER:
        html = build_vs_page(episodes, lang, today)
        out = os.path.join(HERE, vs_filename(lang))
        with open(out, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"generated {out} ({len(html)} bytes, lang={lang}, vs)")
    for name, content in [("sitemap.xml", build_sitemap(episodes, today)),
                          ("robots.txt", build_robots()),
                          ("about.html", build_about_page())]:
        out = os.path.join(HERE, name)
        with open(out, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"generated {out} ({len(content)} bytes)")


if __name__ == "__main__":
    main()
