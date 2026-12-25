import re
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path('/home/claude/game'); R=[]
def chk(n,c,d=''): R.append(n) if not c else None; print('ok  ' if c else 'FAIL',n,d)
HIDE="""(()=>{let h=true;Object.defineProperty(document,'hidden',{get:()=>h,configurable:true});Object.defineProperty(document,'visibilityState',{get:()=>h?'hidden':'visible',configurable:true});window.__show=()=>{h=false;document.dispatchEvent(new Event('visibilitychange'))};})()"""
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context()
    ctx.route('**/*fonts.g*', lambda r: r.abort())
    ctx.route('**/js/cloud.js', lambda r: r.fulfill(body=re.sub(r"const CLOUD = \{[^}]*\};", "const CLOUD = { url: '', key: '' };", (ROOT/'js'/'cloud.js').read_text(encoding='utf8')), content_type='application/javascript'))
    a=ctx.new_page(); a.goto((ROOT/'index.html').as_uri()); a.evaluate("localStorage.clear()"); a.reload(); a.wait_for_timeout(300)
    a.click('#tutSkipStory'); a.fill('#ctName','시험'); a.click('#ctNext'); a.fill('#ctAbility','검사'); a.click('#ctRandom'); a.click('#ctDone'); a.click('#tutSkip'); a.click('[data-weapon="훈련용 검"]'); a.click('#tutWeaponOk'); a.wait_for_timeout(300)
    a.evaluate("state.credits=1234;save()"); a.wait_for_timeout(100)
    # 숨은 채 열린 창(프리렌더·백그라운드 탭)
    h=ctx.new_page(); h.add_init_script(HIDE); h.goto((ROOT/'index.html').as_uri()); h.wait_for_timeout(1800)
    h.evaluate("save()"); h.wait_for_timeout(200)
    chk('hidden_tab_does_not_lock_active', a.locator('#tabLock').count()==0)
    a.evaluate("state.credits=5555;save()"); a.wait_for_timeout(200)
    chk('active_still_saves', a.evaluate("JSON.parse(localStorage.getItem(SAVE_KEY)).credits")==5555)
    chk('hidden_tab_not_locked_either', h.locator('#tabLock').count()==0)
    # 숨은 창을 보이게 하면: 그사이 A가 진행했으니 새로 불러와 최신 진행 + A는 멈춤
    with h.expect_navigation(): h.evaluate("__show()")
    h.wait_for_timeout(1500); h.evaluate("__show()"); h.wait_for_timeout(300)
    chk('revealed_tab_loads_latest', h.evaluate("state.credits")==5555, h.evaluate("state.credits"))
    a.wait_for_timeout(300)
    chk('old_tab_locks_when_other_shown', a.locator('#tabLock').count()==1)
    # 보이는 새 창을 직접 열면 기존처럼 옛 창이 멈춘다
    c=ctx.new_page(); c.goto((ROOT/'index.html').as_uri()); c.wait_for_timeout(800)
    h.wait_for_timeout(200)
    chk('visible_new_tab_locks_old', h.locator('#tabLock').count()==1 and c.locator('#tabLock').count()==0)
    b.close()
print('FAILED',R)
