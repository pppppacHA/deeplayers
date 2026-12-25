"""2026-10-27 1차 기능 단독 테스트 (빠름). python3 tests/feat_test.py
고기·가죽 분류/옛 이름 변환, 분실물 보관함, 가방 가득 경고, 캠프 신호기, 한계 돌파, 칭호, 공방·캠프 의뢰, 새 펫, 펫 그리드, 회복 미리보기, RP 탭, 동행 도착 맞추기"""
import json, re
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent
URL = (ROOT / 'index.html').as_uri()
STUB = ".material-symbols-rounded{color:transparent!important}"
FAIL, N = [], [0]
def check(n, c, info=None):
    N[0] += 1
    if not c: FAIL.append(n); print('FAIL', n, str(info)[:300], flush=True)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 1440, 'height': 900}); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: (errs.append(str(e)), print('PAGEERROR', e)))
    pg.route('**/*fonts.g*', lambda r: r.abort())
    ctx.route('**/js/cloud.js', lambda r: r.fulfill(body=re.sub(r"const CLOUD = \{[^}]*\};", "const CLOUD = { url: '', key: '' };", (ROOT/'js'/'cloud.js').read_text(encoding='utf8')), content_type='application/javascript; charset=utf-8'))
    pg.goto(URL); pg.evaluate("localStorage.clear()"); pg.reload(); pg.add_style_tag(content=STUB); pg.wait_for_timeout(250)
    ev = pg.evaluate
    pg.click('#tutSkipStory'); pg.fill('#ctName', '시험'); pg.click('#ctNext'); pg.fill('#ctAbility', '검사'); pg.click('#ctRandom'); pg.click('#ctDone'); pg.click('#tutSkip'); pg.click('[data-weapon="훈련용 검"]'); pg.click('#tutWeaponOk'); pg.wait_for_timeout(100)

    # --- 고기·가죽 분류 ---
    check('beast_items_by_class', ev("['포유류 고기','조류 고기','파충류 고기','양서류 고기','어류 고기','절지류 고기','포유류 가죽','두꺼운 포유류 가죽'].every(n=>ITEMS[n])&&!ITEMS['숲 늑대 고기']&&!ITEMS['숲 늑대 가죽']"))
    check('beast_drops_use_class', ev("DANGER_ZONES.every(z=>z.terrains.every(t=>t.monsters.every(m=>m.kind!=='짐승'||m.drops.every(([n])=>ITEMS[n]&&/^(두꺼운 )?(포유류|조류|파충류|양서류|어류|절지류) (고기|가죽)$/.test(n)))))"))
    check('beast_groups_for_recipes', ev("MAT_GROUPS['고기'].includes('포유류 고기')&&MAT_GROUPS['가죽'].includes('조류 가죽')&&MAT_GROUPS['두꺼운 가죽'].includes('두꺼운 절지류 가죽')"))
    r = ev("""(()=>{const raw=JSON.parse(JSON.stringify(state));raw.inventory['재료']=[{n:'숲 늑대 고기',q:10},{n:'붉은 여우 고기',q:95},{n:'숲 늑대 가죽',q:3},{n:'황금 전갈 가죽',q:2}];raw.codex.items['숲 늑대 고기']=1;raw.storage={'멧돼지 가죽':4};
      raw.mail=[{id:1,from:'x',subject:'s',body:'b',items:[['갈매기 떼 고기',2]],at:Date.now()}];const h=sanitize(raw);return {inv:h.inventory['재료'],cx:[!!h.codex.items['포유류 고기'],!!h.codex.items['숲 늑대 고기']],st:h.storage,mail:h.mail[0].items}})()""")
    check('legacy_beast_items_mapped_and_merged', r['inv'] == [{'n': '포유류 고기', 'q': 99}, {'n': '포유류 고기', 'q': 6}, {'n': '포유류 가죽', 'q': 3}, {'n': '두꺼운 절지류 가죽', 'q': 2}], r)
    check('legacy_beast_in_codex_storage_mail', r['cx'] == [True, False] and r['st'] == {'포유류 가죽': 4} and r['mail'] == [['조류 고기', 2]], r)
    check('legacy_beast_in_item_list', ev("JSON.stringify(cleanItemList([['숲 늑대 고기',3],['모르는 것',1]]))") == '[["포유류 고기",3]]')

    # --- 분실물 보관함 / 가방 가득 ---
    check('lostbox_put_limits_slots', ev("(()=>{state.lostBox=[];const a=lostBoxPut('목재',150),b=lostBoxPut('석재',600);return [a,b,state.lostBox.length]})()") == [150, 297, 5])
    check('lostbox_in_hq_choices', ev("LOCATIONS['본부'].groups.some(g=>g.items.includes('분실물 보관함'))"))
    check('lostbox_take_only_at_hq', ev("(()=>{state.location='상점가';const e=lostBoxTake(0);state.location='본부';const r=lostBoxTake(0);return [typeof e,r&&r.n]})()") == ['string', '목재'])
    ev("(()=>{closeModal();state.location='본부';renderAction()})()"); pg.click('#choices button:has-text("분실물 보관함")'); pg.wait_for_timeout(80)
    check('lostbox_modal_cells', pg.locator('.lostbox-grid > *').count() == 5 and pg.locator('[data-act="lostbox-take"]').count() == 4)
    pg.click('[data-act="lostbox-all"]'); pg.wait_for_timeout(60)
    check('lostbox_take_all_moves_to_bag', ev("state.lostBox.length") < 4 and ev("countItem('석재')") > 0)
    ev("closeModal()")
    r = ev("""(()=>{state.lostBox=[];const inv=JSON.stringify(state.inventory);const cap=bagCapacity();let i=0;while(usedSlots()<cap){state.inventory['장비'].push({n:'훈련용 검',q:1});if(++i>200)break}
      state.pending={id:Object.keys(ACTIONS).find(k=>ACTIONS[k].kind==='gather'),result:{text:'t',items:[['석영 모래',5]],exp:0,money:0,hp:0,sp:0}};const c=claimResult();
      const full=bagFull(),msg=startAction(Object.keys(ACTIONS).find(k=>ACTIONS[k].kind==='gather'));state.inventory=JSON.parse(inv);return {boxed:c.boxed,lost:c.lost,box:state.lostBox.length,full,msg}})()""")
    check('full_bag_reward_goes_to_lostbox', r['boxed'] == [['석영 모래', 5]] and r['lost'] == [] and r['box'] == 1, r)
    check('full_bag_blocks_exploring', r['full'] and r['msg'] == ev("BAG_FULL_MSG"), r)
    ev("state.lostBox=[]")

    # --- 캠프 신호기 ---
    check('beacon_items_and_shop', ev("DANGER_ZONES.every(z=>ITEMS[`${z.id} 캠프 신호기`]&&ITEMS[`${z.id} 캠프 신호기`].use.camp===z.id&&SHOPS[z.id].special.some(r=>r[0]===`${z.id} 캠프 신호기`))"))
    check('beacon_camp_labels', ev("JSON.stringify(campsOf('제1구역').map(c=>c.label))") == '["북쪽 캠프","남쪽 캠프"]' and ev("campsOf('제7구역').length") >= 1)
    ev("(()=>{state.dungeon=null;state.location='본부';addItem('제2구역 캠프 신호기',1);renderBag()})()")
    ev("openItem ? 0 : 0") if False else None
    r = ev("(()=>{const e=useBeacon('제2구역 캠프 신호기',1),c=campsOf('제2구역')[1];return [e,state.dungeon&&state.dungeon.zone,state.dungeon&&state.dungeon.x===c.x&&state.dungeon.y===c.y,countItem('제2구역 캠프 신호기'),tileOf(zoneOf('제2구역'),c.x,c.y)]})()")
    check('beacon_warps_to_chosen_camp', r == [None, '제2구역', True, 0, 'C'], r)
    check('beacon_not_healing', ev("useGain('제2구역 캠프 신호기',1).hp===0&&useItem('제2구역 캠프 신호기',1)===false"))
    ev("(()=>{leaveDungeon();state.location='본부'})()")

    # --- 한계 돌파 / 레벨 ---
    r = ev("""(()=>{const c=state.character,b=[c.level,c.rank,state.flags.cap35,state.vitals.exp];c.rank='B';const a=nextPromo()&&nextPromo().id;c.rank='A';const qs=nextPromo()&&nextPromo().id;c.rank='S';const q=nextPromo();c.level=30;state.vitals.exp=0;const g0=gainExp(99999);
      state.flags.cap35=true;const g1=gainExp(999999);const lv=c.level,cap=levelCap();state.flags.cap35=b[2];c.level=b[0];c.rank=b[1];state.vitals.exp=b[3];return {a,qs,q:q&&q.id,cap:q&&q.cap,g0,lv,capv:cap}})()""")
    check('cap_quest_after_rank_a', r['a'] == 'promo_a' and r['qs'] == 'promo_s' and r['q'] == 'limit_35' and r['cap'] == 35, r)
    check('rank_s_quest_and_titles', ev("(()=>{const q=QUESTS.find(x=>x.promo==='S');const zs=new Set(q.need.parts.filter(p=>p.type==='kill').map(p=>DANGER_ZONES.find(z=>z.terrains.some(t=>(t.monsters||[t.monster]).some(m=>m&&m.name===p.monster))).id));return zs.size===7&&TITLES.includes('죽음을 두려워하지 않는')&&TITLES.includes('인간성 그 너머로')})()"))
    check('level_capped_until_quest', r['g0'] == 0 and r['lv'] == 35 and r['capv'] == 35, r)
    check('cap_quest_not_taken_by_default', ev("!isTaken(QUESTS.find(q=>q.id==='limit_35'))"))
    check('cap_level_sanitized', ev("(()=>{const raw=JSON.parse(JSON.stringify(state));raw.character.level=34;raw.flags.cap35=false;const a=sanitize(raw).character.level;const r2=JSON.parse(JSON.stringify(state));r2.character.level=34;r2.flags.cap35=true;return [a,sanitize(r2).character.level]})()") == [30, 34])

    # --- 칭호 ---
    check('new_titles_defined', ev("['맡은 바를 다 하는','그럼에도 나 자신','승부다!','장사꾼','주머니가 두둑한','부지런한 손','공방의 주인','만물 제작자','한계를 넘어선'].every(n=>TITLE_DEFS.some(t=>t[0]===n))"))
    check('stat_titles_at_30', ev("STAT_PEAK_NEED") == 30)
    r = ev("""(()=>{const b=JSON.stringify({t:state.titles,q:state.questCount,f:state.flags,m:state.money,e:state.crEarned,l:state.crLast,cx:state.codex.recipes});
      state.questCount=40;state.flags.rpChat=true;state.flags.marketSell=true;state.crLast=state.money;state.money+=5000;const got=checkTitles();
      state.codex.recipes={};RECIPES.slice(0,31).forEach(r=>state.codex.recipes[r.out]=1);checkTitles();const a=state.titles.includes('부지런한 손');RECIPES.slice(0,41).forEach(r=>state.codex.recipes[r.out]=1);checkTitles();const c=[state.titles.includes('부지런한 손'),state.titles.includes('공방의 주인')];
      const o=JSON.parse(b);state.titles=o.t;state.questCount=o.q;state.flags=o.f;state.money=o.m;state.crEarned=o.e;state.crLast=o.l;state.codex.recipes=o.cx;return {got,a,c}})()""")
    check('titles_awarded', all(t in r['got'] for t in ['맡은 바를 다 하는', '그럼에도 나 자신', '장사꾼', '주머니가 두둑한']), r)
    check('craft_title_evolves', r['a'] and r['c'] == [False, True], r)
    ev("closeModal();openSystem('도감')"); pg.click('[data-act="codex-tab"][data-codex="칭호"]'); pg.wait_for_timeout(60)
    check('title_codex_lists_all_hides_hidden', pg.locator('.title-dex').count() == ev("TITLE_DEFS.length") and '???' in pg.inner_text('#codexRoot') and '착한 사마리아인' not in pg.inner_text('#codexRoot'))
    ev("closeModal()")

    # --- 임무 ---
    check('workshop_quests_daily', ev("QUESTS.filter(q=>q.daily==='ws'&&boardDailyOk(q)).length") == ev("WORKSHOP_DAILY") and ev("EASY_RECIPES.every(([n])=>RECIPES.some(r=>r.out===n&&r.rank==='F'))"))
    check('camp_quests_local_items', ev("DANGER_ZONES.every(z=>{const ids=CAMP_QUESTS[z.id];return ids.length>=2&&ids.filter(id=>id.startsWith('cd_')).every(id=>{const q=QUESTS.find(x=>x.id===id),other=DANGER_ZONES.filter(o=>o!==z).flatMap(o=>o.terrains.flatMap(t=>t.gather));return q.board===z.id&&!other.includes(q.need.name)})&&QUESTS.filter(q=>q.daily==='camp'&&q.board===z.id&&boardDailyOk(q)).length===Math.min(CAMP_DAILY,ids.length)})"))
    check('fishing_quests_exist', ev("QUESTS.filter(q=>/낚시 의뢰|신선한 생선/.test(q.title)).length") >= 5)
    check('craft_mastery_multiplier', ev("(()=>{const m=JSON.stringify(state.mastery);state.mastery={};state.crafting={index:RECIPES.findIndex(r=>r.out==='나무 숟가락'),out:'나무 숟가락',qty:1,ready:true,used:[]};collectCraft();const v=state.mastery['목공']|0;state.mastery=JSON.parse(m);return v})()") == ev("MASTERY_GAIN.craft*2"))
    check('exercise_adds_bag_slots', ev("(()=>{const m=JSON.stringify(state.mastery),c0=bagCapacity();state.mastery={'운동':MASTERY_NEED(1)+MASTERY_NEED(2)};const c1=bagCapacity();state.mastery=JSON.parse(m);return c1-c0})()") == 2)

    # --- 펫 ---
    check('new_pets', ev("['들쥐','고슴도치','들고양이','꼬마 용','두더지','눈토끼'].every(n=>PET_SPECIES[n]&&ACTIONS[Object.keys(ACTIONS).find(k=>ACTIONS[k].pet===n)])"))
    r = ev("""(()=>{const z=zoneOf('제1구역'),t=z.terrains.find(x=>x.name==='깊은 숲');const old=PET_WILD_APPEAR;PET_WILD_APPEAR=1;state.character.level=10;enterDungeon('제1구역');const d=state.dungeon;let pos=null;z.map.forEach((row,y)=>[...row].forEach((ch,x)=>{if(!pos&&terrainIndex(ch)===z.terrains.indexOf(t))pos=[x,y]}));
      d.x=pos[0];d.y=pos[1];const shown=tameShown2(z,d.x,d.y,d.seed),ids=currentGroups()[0].items;addItem('감자',2);const e=startAction(t.tameId2,0,'감자');PET_WILD_APPEAR=old;return {shown,has:ids.includes(t.tameId2),e,pet:state.active&&state.active.id}})()""")
    check('wild_pet_tame_action', r['has'] and r['e'] is None and r['pet'] == '제1구역 깊은 숲 고슴도치 길들이기', r)
    ev("(()=>{state.active=null;leaveDungeon();state.location='개인실'})()")
    r = ev("""(()=>{['숲 늑대','멧돼지','모래게'].forEach(n=>addPet(n));const p=state.pets[0];p.full=100;p.fullAt=Date.now()-12*3600e3;p.bond=0;const a=petFull(p);p.bond=100;const b2=petFull(p);
      state.petBowl={'감자':2};const n0=countItem('감자');removeItem('감자',n0);state.petActive=-1;const e=sendExpedition(1,'제1구역');return {a:Math.round(a),b:Math.round(b2),e,bowl:state.petBowl['감자'],exp:!!state.pets[1].exp}})()""")
    check('bond_slows_hunger', r['a'] == 50 and r['b'] == 75, r)
    check('expedition_uses_bowl_food', r['e'] is None and r['bowl'] == 1 and r['exp'], r)
    ev("closeModal();openPets()"); pg.wait_for_timeout(60)
    check('pet_grid_cards', pg.locator('.pet-card').count() == ev("state.pets.length") and pg.locator('.pet-row').count() == 1 and '탐험' in pg.inner_text('.pet-card[data-i="1"]'))
    pg.click('.pet-card[data-i="2"]'); pg.wait_for_timeout(50)
    check('pet_grid_select_shows_detail', pg.locator('.pet-card.selected[data-i="2"]').count() == 1 and pg.locator('[data-act="pet-stroke"][data-i="2"]').count() == 1)
    ev("closeModal()")

    # --- 회복 미리보기 / 퀵슬롯 / RP / 동행 ---
    ev("(()=>{state.vitals.hp=30;addItem('응급 키트',2);renderBag();renderBars()})()")
    check('gain_bars_html', 'class="gain"' in ev("gainBarsHtml('응급 키트',1)") and 'HP' in ev("gainBarsHtml('응급 키트',1)"))
    check('quick_hover_preview_on_bars', ev("(()=>{renderBars(useGain('응급 키트',1));const g=!!document.querySelector('#bars .gain');renderBars();return g&&!document.querySelector('#bars .gain')})()"))
    check('rp_tab_and_bell', pg.locator('[data-chat="RP"]').count() == 1 and pg.locator('.bell-tab[data-chat="알림"]').count() == 1 and ev("CHAT_TABS.includes('RP')"))
    ev("closeModal()"); ev("document.querySelector('[data-chat=\"RP\"]').click()"); pg.fill('#chatInput', '안녕'); pg.press('#chatInput', 'Enter'); pg.wait_for_timeout(60)
    check('rp_chat_gives_title', ev("state.flags.rpChat===true&&state.titles.includes('그럼에도 나 자신')"))
    r = ev("(()=>{enterDungeon('제1구역');const d=state.dungeon;const z=zoneOf('제1구역');let t=null;z.map.forEach((row,y)=>[...row].forEach((ch,x)=>{if(!t&&terrainIndex(ch)>=0&&Math.abs(x-d.x)+Math.abs(y-d.y)===1)t=[x,y]}));state.vitals.sp=100;const eta=Date.now()+90000;const e=startMove(t[0],t[1]);const before=state.active.endAt;syncArrive(eta);return [e,Math.abs(state.active.endAt-eta)<2000||state.active.endAt===state.active.startAt+Math.round((before-state.active.startAt)*2),state.active.synced===true]})()")
    check('follow_sync_arrival', r[0] is None and r[1] and r[2], r)
    ev("(()=>{state.active=null;leaveDungeon()})()")
    check('results_cleared_on_new_action', ev("(()=>{state.results=[{t:'x',text:'y',gain:[],loss:[]}];state.location='개인실';const id=Object.keys(ACTIONS).find(k=>ACTIONS[k].kind==='rest');startAction(id);const n=state.results.length;state.active=null;return n})()") == 0)
    check('codex_sources_full', '외 ' not in ev("Object.keys(ITEMS).map(n=>sourceText(n)).join('|')"))
    check('max_announce_center', ev("/^rank:(?:[A-Z]|MAX)$/.test('rank:MAX')"))
    # --- 2차: 훈련장 ---
    ev("closeModal()")
    check('training_ground_node', ev("(()=>{state.dungeon=null;state.active=null;state.pending=null;const r=travelTo('훈련장');renderMap();renderAction();return !r.err&&state.location==='훈련장'})()") and pg.locator('[data-choice="대련장"]').count() == 1 and pg.locator('[data-choice="보스전 안내"]').count() == 1)
    check('duel_sim_deterministic', ev("(()=>{const f=[{team:1,...duelClean(duelSnap(),'가')},...duelDummies(2)];const a=JSON.stringify(duelSim(f,12345)),b=JSON.stringify(duelSim(f,12345)),c=duelSim(f,12345);return a===b&&c.log.length>0&&[1,2].includes(c.win)&&c.log.every(e=>e.sup!==undefined||e.ctr||(e.d>=1&&e.d<=6))})()"))
    check('duel_text_by_main_stat', ev("(()=>{const f=[{team:1,...duelClean({name:'가',main:'agi',hp:100,atk:10},'가')},{team:2,...duelClean({name:'나',main:'str',hp:100,atk:10},'나')}];return DUEL_STATS.every(k=>DUEL_LINES[k].length===5)&&duelText({a:0,t:1,d:6,dmg:9,dodge:false,ko:false,s:0},f).startsWith('🎲6')})()"))
    check('duel_snap_clamped', ev("JSON.stringify(duelClean({hp:99999,atk:-5,ev:3,main:'x',win:'<b>'+'가'.repeat(60)}))") == ev("JSON.stringify(duelClean({hp:600,atk:1,ev:.5,main:'str',win:'b'+'가'.repeat(39)}))"))
    pg.wait_for_selector('[data-choice="훈련 메시지"]', timeout=10000); ev("document.querySelector('[data-choice=\"훈련 메시지\"]').click()"); pg.wait_for_selector('#tmWin', timeout=10000); pg.fill('#tmWin', '좋은 승부!'); pg.fill('#tmLose', '다음엔 안 져'); pg.click('[data-act="tmsg-save"]'); pg.wait_for_timeout(40)
    check('train_msg_saved', ev("state.trainMsg.win") == '좋은 승부!' and ev("duelSnap().lose") == '다음엔 안 져')
    pg.click('[data-choice="대련장"]'); pg.wait_for_timeout(60); pg.click('[data-act="duel-practice"][data-n="1"]'); pg.wait_for_timeout(60)
    check('practice_duel_plays', pg.locator('#duelRoot').count() == 1)
    ev("view.duelTimer&&clearInterval(view.duelTimer);(()=>{const fs=[{team:1,me:true,...duelClean(duelSnap(),state.character.name)},...duelDummies(1)];duelPlay(fs,7,0)})()")
    pg.wait_for_selector('.duel-result', timeout=120000)
    check('practice_duel_result_and_title', pg.locator('.duel-result').count() == 1 and ev("state.titles.includes('승부다!')"))
    ev("closeModal()"); pg.click('[data-choice="보스전 안내"]'); pg.wait_for_timeout(40)
    check('boss_info_modal', 'D20' in pg.inner_text('#modalBody') and '3일' in pg.inner_text('#modalBody'))
    ev("closeModal()")
    # --- '?' 칸 저널 이후 선택지 (히든) ---
    r = ev("""(()=>{closeModal();state.active=null;state.pending=null;const z=zoneOf('제1구역');enterDungeon('제1구역');const d=state.dungeon;z.map.forEach((row,y)=>[...row].forEach((ch,x)=>{if(ch==='?'){d.x=x;d.y=y}}));
      const before=currentGroups()[0].items.length;const bj=JSON.stringify(state.journals);Object.keys(QMARKS).forEach(k=>state.journals[k]=1);const ids=currentGroups()[0].items;
      const e=startAction(QMARK_ACTS['제1구역'][1].id);const t=state.pending&&state.pending.result.text;state.pending=null;const bit=state.qact['제1구역'];state.journals=JSON.parse(bj);const after=currentGroups()[0].items.length;leaveDungeon();
      return {before,n:ids.length,e,solo:QMARK_ACTS['제1구역'][1].solo.includes(t),bit,after}})()""")
    check('qmark_acts_after_all_journals', r['before'] == 1 and r['n'] == 4 and r['after'] == 1 and r['e'] is None and r['solo'] and r['bit'] == 2, r)
    check('qmark_acts_data_complete', ev("Object.keys(QMARKS).every(z=>QMARK_ACTS[z]&&QMARK_ACTS[z].length===3&&QMARK_ACTS[z].every(q=>q.solo.length===5&&['p2','p3','p4'].every(k=>q[k].length===3)))"))
    check('qmark_acts_not_in_patch_notes', all(q not in ev("POSTS['공지'].map(p=>p[1]).join()") for q in ['갈대 피리', '머무르기']))
    check('tile_icon_size_original', ev("(()=>{enterDungeon('제1구역');renderMap();const i=document.querySelector('.tile .material-symbols-rounded');const f=parseFloat(getComputedStyle(i).fontSize);leaveDungeon();renderMap();return f>=17})()"))
    check('topbar_divider_back', ev("getComputedStyle(document.querySelector('.topbar')).borderBottomStyle") != 'none')
    # --- 피드백 패치 ---
    check('recipe_field_shown', ev("craftField('나무 숟가락')") == '목공' and '[목공]' in ev("codexEntries('레시피').find(e=>e.name==='나무 숟가락').desc"))
    check('camp_quests_rotate_kill_and_item', ev("DANGER_ZONES.every(z=>{const l=QUESTS.filter(q=>q.board===z.id&&(!q.daily||boardDailyOk(q)));return l.filter(q=>q.need.type==='kill').length===CAMP_KILL_DAILY&&l.filter(q=>q.need.type==='item').length===CAMP_DAILY&&l.every(q=>q.daily)})"))
    check('camp_quests_change_by_day', ev("DANGER_ZONES.some(z=>{const d=t=>QUESTS.filter(q=>q.board===z.id&&q.daily&&boardDailyOk(q,t)).map(q=>q.id).join();return [1,2,3,4,5].some(k=>d(Date.now()+k*864e5)!==d(Date.now()))})"))
    check('hq_hunt_quests_daily', ev("QUESTS.filter(q=>q.daily==='hq'&&boardDailyOk(q)).length") == ev("HQ_HUNT_DAILY") and ev("QUESTS.filter(q=>q.daily==='hq').every(q=>q.need.type==='kill'&&q.title.includes('사냥'))"))
    check('hidden_gear_visible_to_others', 'data-tip-title="안대"' in ev("otherEquipHtml({'얼굴':'안대'},'')"))
    ev("(()=>{state.todos=[];addTodo('a');addTodo('b');renderSide()})()")
    check('todo_bulk_check', ev("(()=>{A['todo-all']({dataset:{on:'1'}});const a=state.todos.every(t=>t.done);A['todo-all']({dataset:{on:'0'}});return a&&state.todos.every(t=>!t.done)})()"))
    check('two_camps_have_different_quests', ev("DANGER_ZONES.filter(z=>campsOf(z.id).length===2).every(z=>{const a=QUESTS.filter(q=>q.board===z.id&&q.daily&&boardDailyOk(q,undefined,0)).map(q=>q.id),b=QUESTS.filter(q=>q.board===z.id&&q.daily&&boardDailyOk(q,undefined,1)).map(q=>q.id);return a.length===4&&b.length===4&&a.every(id=>!b.includes(id))})"))
    check('duel_team_support', ev("(()=>{const f=[{team:1,...duelClean(duelSnap(),'가')},...duelDummies(2,1),...duelDummies(3)];for(let s=1;s<40;s++){const r=duelSim(f,s);if(r.log.some(e=>e.sup!==undefined)&&r.log.some(e=>e.bo))return duelText(r.log.find(e=>e.sup!==undefined),f).includes('지원')}return false})()"))
    check('chat_unread_badge', ev("typeof unreadOf==='function'&&unreadOf('길드')===0&&typeof chatMarkSeen==='function'"))  # 서버 연결 상태 동작은 cloud_test
    check('herb_salve_is_medicine', ev("craftCat('약초 연고')") == '약')
    r = ev("(()=>{const q=QUESTS.find(x=>x.daily==='hq');state.questTaken[q.id]=true;state.qprog[q.id]=2;const e=abandonQuest(q.id);return [e,!!state.questTaken[q.id],state.qprog[q.id]===undefined,abandonQuest('adapt')!==null]})()")
    check('quest_abandon', r == [None, False, True, True], r)
    check('duel_all_lines_shown', ev("(()=>{const fs=[{team:1,me:true,...duelClean({...duelSnap(),win:'승리 대사',lose:'패배 대사'},state.character.name)},...duelDummies(1,1),...duelDummies(2)];closeModal();modal('t',duelRoomHtml({id:0},fs));const sim=duelSim(fs,5);state.duelSeen=[];duelPlay(fs,5,0);return sim})()") is not None)
    pg.wait_for_selector('.duel-result', timeout=60000)
    check('duel_all_lines_shown_count', pg.locator('#duelEnd .duel-say').count() == 4, pg.inner_text('#duelEnd'))
    ev("(()=>{const fs=[{team:1,me:true,...duelClean({...duelSnap(),win:'',lose:''},state.character.name)},{team:2,...duelClean({...duelSnap(),win:'',lose:''},'상대')}];closeModal();modal('t',duelRoomHtml({id:0},fs));duelPlay(fs,9,0)})()")
    pg.wait_for_selector('.duel-result', timeout=60000)
    check('duel_default_lines_for_everyone', pg.locator('#duelEnd .duel-say').count() == 2, pg.inner_text('#duelEnd'))
    ev("closeModal()")
    check('craft_every_recipe_has_group_and_tag', ev("RECIPES.every(r=>['장비','소모품','약','기타'].includes(craftGroup(r.out))&&craftTagsOf(r.out).length&&!craftTagsOf(r.out).includes(CRAFT_NOTAG))"))
    check('rare_delivery_quests_pay_more', ev("QUESTS.filter(q=>q.rareBoost).length") >= 1, ev("QUESTS.filter(q=>q.rareBoost).map(q=>q.id).join()"))
    check('craft_etc_has_pet_acc', ev("craftGroup('석영 방울')==='기타'&&craftGroup('펫 사료')==='소모품'"))
    ev("closeModal();window.__left=0;window.__room={id:77,title:'t',status:'open',seed:5,host:true,members:[{team:1,me:true,host:true,snap:duelSnap()}]};Cloud.duelView=async()=>window.__room;Cloud.duelLeave=async()=>{window.__left++};openDuelRoom(window.__room)")
    pg.wait_for_timeout(100); ev("document.querySelector('#closeModal').click()"); pg.wait_for_timeout(100)
    check('duel_x_minimizes_not_leaves', ev("view.duelMin===77&&window.__left===0"), ev("[view.duelMin,view.duelRoom,window.__left]"))
    ev("openSettings()"); pg.wait_for_timeout(100); ev("closeModal()"); pg.wait_for_timeout(4600)
    check('duel_minimized_room_stays', ev("view.duelMin===77&&!!document.querySelector('#duelChip')&&window.__left===0"), ev("[view.duelMin,window.__left]"))
    ev("document.querySelector('#duelChip').click()"); pg.wait_for_timeout(300)
    check('duel_minimized_room_restores', pg.locator('#duelRoot').count() == 1 and ev("view.duelRoom===77&&!document.querySelector('#duelChip')"))
    ev("void (Cloud.duelView=async()=>{throw new Error('net')})"); ev("document.querySelector('[data-act=duel-min]').click()"); pg.wait_for_timeout(100); ev("document.querySelector('#duelChip').click()"); pg.wait_for_timeout(200)
    check('duel_restore_error_keeps_room', ev("view.duelMin===77&&!!document.querySelector('#duelChip')"))
    ev("view.duelMin=null;duelChip();stopDuelTimers()")
    ev("void (Cloud.duelView=async(id)=>id===88?window.__r2:window.__room);window.__r2={id:88,title:'t2',status:'open',seed:6,host:true,members:[{team:1,me:true,host:true,snap:duelSnap()}]};window.__room.members.push({team:2,snap:{...duelSnap(),name:'상대'}});openDuelRoom(window.__room);closeModal();view.duelMin=null;duelChip();stopDuelTimers();openDuelRoom(window.__r2)")
    pg.wait_for_timeout(100); ev("closeModal()"); pg.wait_for_timeout(300)
    check('duel_chip_shows_current_room', ev("document.querySelector('#duelChip').textContent.includes('A 1 · B 0')"), ev("document.querySelector('#duelChip').textContent"))
    ev("view.duelMin=null;duelChip();stopDuelTimers()")
    r = ev("(()=>{closeModal();state.duelBets={};state.duelEscrow=null;state.money=500;const e1=escrowSet(70,{cr:40});const e2=escrowSet(70,{cr:100});const m1=state.money;const e3=escrowSet(70,{cr:200});const m2=state.money;escrowSet(70,null);const m3=state.money;return [e1,e2,m1,m2,m3]})()")
    check('duel_escrow_min_change_refund', r[0] and r[1] is None and r[2] == 400 and r[3] == 300 and r[4] == 500, r)
    r = ev("(()=>{state.money=1000;state.duelBets={};state.duelEscrow=null;escrowSet(71,{cr:100});const me={team:1,me:true,...duelClean(duelSnap(),state.character.name),bet:{cr:100}};const fs=[me,{team:2,...duelClean(duelSnap(),'갑'),bet:{cr:300}},{team:2,...duelClean(duelSnap(),'을'),bet:{cr:50}}];const sim=duelSim(fs,4242);const b=duelBetResolve(4242,fs,sim,71);duelBetResolve(4242,fs,sim,71);const m1=state.money;const t=duelBetSettle(4242);duelBetSettle(4242);return [m1,state.money,b.won,t,state.duelEscrow]})()")
    check('duel_bet_individual_settle_once', r[0] == 900 and r[1] == (900 + 100 + 332 if r[2] else 900) and r[4] is None, r)  # 이기면 (300+50)×0.95=332
    check('duel_bet_rule', ev("(()=>{const a={team:1,name:'가'},b={team:2,name:'나'},c={team:2,name:'다'};return [betRuleError([a,b]),betRuleError([{...a,bet:{cr:50}},b]),betRuleError([{...a,bet:{item:'목재',qty:1}},{...b,bet:{cr:50}},{...c,bet:{cr:50}}]),betRuleError([{...a,bet:{item:'목재',qty:2}},{...b,bet:{cr:50}},{...c,bet:{cr:60}}])].map(x=>x?1:0).join('')})()") == '0110')
    check('duel_bet_cant_overpay_or_locked', ev("(()=>{state.duelEscrow=null;state.money=30;const a=escrowSet(72,{cr:50});addItem('목재',3);toggleLock('목재');const b=escrowSet(72,{item:'목재',qty:1});toggleLock('목재');return !!a&&!!b&&state.money===30&&!state.duelEscrow})()"))
    check('duel_stake_sanitized', ev("[cleanBet({cr:5}),cleanBet({cr:9999}),cleanBet({item:'없는템',qty:1}),cleanBet({item:'목재',qty:99}),JSON.stringify(cleanBet({cr:'60'}))].join('|')") == '||||{"cr":60}')
    check('item_lock_blocks_discard_sell', ev("(()=>{addItem('목재',2);toggleLock('목재');const d=discardItem('목재',1);const ok=typeof d==='string'&&d.includes('잠긴');toggleLock('목재');return ok&&!isLocked('목재')})()"))
    r = ev("(()=>{const s=cardSeats([{name:'나',me:true}]);let ok=true;for(let k=1;k<40;k++){for(const g of ['joker','onecard']){const x=cardSim(g,s,k);if(!x.done||x.rank.length!==4||new Set(x.rank).size!==4)ok=false;const mv=[];let G=cardReplay(g,s,k,mv),n=0;while(G.wait>=0&&n<300){mv.push({seq:mv.length,seat:0,move:n%3?null:{i:0,draw:true},timeout:n%2===1});G=cardReplay(g,s,k,mv);n++;}if(!G.done)ok=false;if(JSON.stringify(cardReplay(g,s,k,mv).rank)!==JSON.stringify(G.rank))ok=false;}}return [ok,s.filter(p=>p.bot).length]})()")
    check('card_replay_deterministic_4_seats', r[0] and r[1] == 3, r)
    ev("closeModal();openCards()"); pg.wait_for_timeout(100); ev("document.querySelector('[data-act=card-practice][data-g=onecard]').click()"); pg.wait_for_timeout(200)
    check('card_my_turn_controls', pg.locator('#cardWin .ct-seat').count() == 4 and pg.locator('#cardRoot [data-act=card-play]').count() >= 5 and pg.locator('#cardTimer').count() == 1)
    ev("(()=>{let n=0;while(view.cg&&!view.cg.G.done&&n<400){cardSubmit(null);n++;}clearTimeout(view.cg.anim);view.cg.anim=0;view.cg.shown=view.cg.G.log.length-1;cardRender();})()"); pg.wait_for_timeout(200)
    check('card_window_controls', pg.locator('#cardWin [data-act=cw-min]').count() == 1 and pg.locator('#cardWin [data-act=cw-restore]').count() == 1 and pg.locator('#cardWin [data-act=cw-close]').count() == 1 and pg.locator('#cardWin .cw-help[data-tip-desc]').count() == 1 and pg.locator('#cardWin .ct-seat.pos-S.me').count() == 1 and pg.locator('#cardWin .ct-seat.pos-N').count() == 1)
    ev("document.querySelector('[data-act=cw-min]').click()"); check('card_window_minimize', ev("document.querySelector('#cardWin').classList.contains('min')")); ev("document.querySelector('[data-act=cw-restore]').click()")
    check('card_practice_plays_to_end', pg.locator('#cardRoot .card-rank li').count() == 4 and pg.locator('#cardAgain:not(.hidden)').count() == 1)
    ev("closeModal();void (Cloud.chatFetch=async()=>[{id:3,name:'갑',body:'안녕'}]);openDuelRoom({id:95,title:'카드방',game:'onecard',status:'open',seed:null,host:true,members:[{team:1,me:true,host:true,snap:duelSnap()},{team:2,snap:{...duelSnap(),name:'갑'}}]})")
    pg.wait_for_timeout(100)
    check('card_room_no_chat_has_stake_ui', pg.locator('#tcIn').count() == 0 and pg.locator('#cardStake').count() == 1 and pg.locator('.card-seat').count() == 4)
    r = ev("(()=>{state.duelBets={};state.duelEscrow=null;state.money=200;const a=escrowSet(96,{cr:5},true),b=escrowSet(96,{cr:150},true),c=escrowSet(96,{cr:40},true);const m=state.money;const seats=[{name:'나',me:true},{name:'갑'},{name:'자동 대원 1',bot:true},{name:'자동 대원 2',bot:true}];let G=null;for(let k=1;k<200;k++){const x=cardSim('onecard',seats,k);if(x.rank.find(i=>!seats[i].bot)===0){G=x;break;}}const bt=cardBetResolve(777,96,G,0);const t=duelBetSettle(777);return [!!a,!!b,c,m,state.money,bt&&bt.won,t]})()")
    check('card_bet_range_and_win', r[0] and r[1] and r[2] is None and r[3] == 160 and r[4] == 160 + 40 + 38, r)  # 사람 2명: 40 + floor(40×0.95)=38
    check('title_rename_and_limit_exp', ev("STAT_PEAK_TITLES.str===\"I'm always angry.\"&&STAT_PEAK_TITLES.luk==='초고교급 희망'&&expMax(30)>expMax(29)*2&&expMax(34)>expMax(30)*2"))
    ev("cwClose();view.duelRoom=null;view.duelWatch=false;stopDuelTimers();view.duelMin=null;duelChip()")
    ev("cwClose();closeModal();openCardTable('joker')"); pg.wait_for_timeout(200)
    r = ev("(()=>{const G=view.cg.G;return [G.wait,document.querySelectorAll('[data-act=card-pick]').length,G.done]})()")
    if r[0] == 0:
        n0 = ev("view.cg.moves.length"); pg.click('[data-act=card-pick]', timeout=5000); pg.wait_for_timeout(100)
        check('card_joker_pick_works', ev("view.cg.moves.length") == n0 + 1)
    else:
        check('card_joker_pick_works', r[2] or r[0] == -1, r)
    ev("cwClose();closeModal()")
    ev("window.__left=0;void (Cloud.duelLeave=async()=>{window.__left++});openDuelRoom({id:91,title:'관전방',status:'open',seed:1,host:false,members:[{team:1,host:true,snap:{...duelSnap(),name:'갑'}},{team:2,snap:{...duelSnap(),name:'을'}}]})")
    pg.wait_for_timeout(100)
    check('duel_watch_mode_ui', ev("document.querySelector('#modalTitle').textContent.startsWith('관전')&&!!document.querySelector('[data-act=duel-unwatch]')&&!document.querySelector('[data-act=duel-leave]')"))
    ev("document.querySelector('#closeModal').click()"); pg.wait_for_timeout(100)
    check('duel_watch_close_does_not_leave_or_minimize', ev("window.__left===0&&!view.duelMin&&!view.duelRoom&&!document.querySelector('#duelChip')"))
    ev("duelInvitesIn([{room:5,from:'친구',title:'한판'}])")
    check('duel_invite_chip', ev("!!document.querySelector('#duelInvChip')&&view.duelInv.id===5"))
    ev("closeModal();window.__fx=0;const h=hitSfx,w=swishSfx,f=sfx;hitSfx=(...a)=>{window.__fx++;h(...a)};swishSfx=(...a)=>{window.__fx++;w(...a)};openMock()"); pg.wait_for_timeout(100)
    ev("document.querySelector('[data-act=mock-start]').click()"); pg.wait_for_timeout(250)
    banner = pg.locator('#duelCut .duel-start').count(); pg.wait_for_timeout(2600)
    check('mock_battle_like_duel', banner == 1 and ev("window.__fx") >= 3 and pg.locator('#mockArena .duel-f').count() == 2 and ev("document.querySelector('#dh1').style.width!=='100%'||document.querySelector('#dh0').style.width!=='100%'"), [banner, ev("window.__fx")])
    ev("closeModal()")
    r = ev("(async()=>{const bak={e:Object.getOwnPropertyDescriptor(Cloud,'enabled'),u:Cloud.user,m:Cloud.marketMine,st:Cloud.marketStatus,a:Cloud.marketAck,l:Cloud.marketList};try{Object.defineProperty(Cloud,'enabled',{get:()=>true,configurable:true});Cloud.user=()=>'tester';Cloud.marketMine=async()=>[];Cloud.marketStatus=async k=>[{id:5,ckey:k[0],item:'목재',qty:0,price:10,status:'sold',sold:3}];Cloud.marketAck=async()=>{};state.market.sell=[{key:'kkkkkk1',id:5,item:'목재',qty:3,price:10,got:0}];state.market.buy=[];state.mseen=[];const m0=state.money;await marketSync();return [state.market.sell.length,state.money-m0,Cloud.enabled===true]}finally{Object.defineProperty(Cloud,'enabled',bak.e);Cloud.user=bak.u;Cloud.marketMine=bak.m;Cloud.marketStatus=bak.st;Cloud.marketAck=bak.a}})()")
    check('market_acked_elsewhere_settles', r[0] == 0 and r[1] == 27, r)  # 3×10 판매, 수수료 10% → 27
    r = ev("(()=>{closeModal();const z=zoneOf('제1구역');state.riftAt={};state.rift=null;state.active=null;state.pending=null;let hit=null;for(let sd=1;sd<600&&!hit;sd++)for(let y=0;y<z.map.length&&!hit;y++)for(let x=0;x<z.map[y].length&&!hit;x++){if(terrainIndex(tileOf(z,x,y))<0)continue;state.dungeon={zone:'제1구역',x,y,seed:sd,seen:{},done:[],rs:{},rf:{}};if(riftShown(z,x,y,sd))hit=[x,y,sd]}if(!hit)return 'none';state.location='제1구역';state.dungeon={zone:'제1구역',x:hit[0],y:hit[1],seed:hit[2],seen:{[hit[0]+','+hit[1]]:1},done:[],rs:{},rf:{}};const inG=currentGroups()[0].items.includes('제1구역 균열 진입');const e=startAction('제1구역 균열 진입');const R=state.rift;return [inG,e,R&&R.cells.length,R&&R.cells.filter(c=>c.k==='boss').length,R&&R.left,riftShown(z,hit[0],hit[1],hit[2])]})()")
    check('rift_appears_and_enters', r == [True, None, 8, 1, 5, False], r)
    ev("renderMap();renderAction();renderMapHead()"); pg.wait_for_timeout(100)
    check('rift_map_and_panel', pg.locator('#mapWorld .rift-board .tile:not(.void)').count() >= 2 and pg.locator('#mapStage.rift').count() == 1 and pg.locator('.rift-help[data-tip-desc]').count() == 1 and pg.locator('[data-act=rift-exit]').count() == 1)
    r = ev("(()=>{const R=state.rift;const i=R.cells.findIndex(c=>c.k==='room'&&Math.abs(c.x-R.cells[0].x)+Math.abs(c.y-R.cells[0].y)===1);const m=riftMove(i);const t0=R.left;const v=riftInvestigate();const v2=riftInvestigate();return [m,t0-R.left,!!v.text,!!v2.err]})()")
    check('rift_move_free_investigate_costs_one', r == [None, 1, True, True], r)
    r = ev("(()=>{const R=state.rift,rare=riftRare();const i=R.cells.findIndex((c,j)=>c.k==='room'&&!c.done&&Math.abs(c.x-R.cells[R.pos].x)+Math.abs(c.y-R.cells[R.pos].y)===1);if(i<0)return ['noadj',rare];riftMove(i);const c0=countItem(rare),o=Math.random;Math.random=()=>0.01;let v;try{v=riftInvestigate()}finally{Math.random=o}return [rare,countItem(rare)-c0,v.good]})()")
    check('rift_good_gives_tile_rare', (r[0] == 'noadj') or (bool(r[0]) and r[1] >= 1 and r[2]), r)
    ev("state.rift.left=4")
    r = ev("(()=>{const R=state.rift;const back=riftMove(0);const at0=R.pos===0;let far=-1;R.cells.forEach((c,j)=>{if(c.seen===true&&j!==0&&Math.abs(c.x-R.cells[0].x)+Math.abs(c.y-R.cells[0].y)>1)far=j;});const unseen=R.cells.findIndex((c,j)=>c.seen!==true&&Math.abs(c.x-R.cells[0].x)+Math.abs(c.y-R.cells[0].y)>1);const bad=unseen>=0?riftMove(unseen):'x';return [back,at0,!!bad]})()")
    check('rift_jump_to_visited_only', r == [None, True, True], r)
    ev("renderMap()"); check('rift_left_badge', pg.locator('#mapStage #riftLeft b').count() == 1)
    ev("save()"); pg.reload(); pg.wait_for_timeout(400)
    check('rift_survives_reload', ev("!!state.rift&&state.rift.cells.length===8&&state.rift.left===4"))
    r = ev("(()=>{const R=state.rift;R.pos=R.cells.findIndex(c=>c.k==='boss');const b=riftBoss();return [!!b.fs,b.fs&&b.fs.length,typeof b.win,R.left]})()")
    check('rift_boss_duel_style', r[0] and r[1] == 2 and r[2] == 'boolean' and r[3] == 3, r)
    ev("(()=>{const R=state.rift;R.left=3;R.boss=false;R.pos=R.cells.findIndex(c=>c.k==='boss');A['rift-boss']()})()")
    pg.wait_for_timeout(600)
    check('rift_boss_no_spoiler_before_result', pg.locator('#duelEnd .duel-result').count() == 0 and '쓰러뜨렸' not in ev("[...document.querySelectorAll('.toast')].map(t=>t.textContent).join(' ')") and not any('균열 보스전' in x for x in ev("[...document.querySelectorAll('#logList li, #log li, .log-item')].map(e=>e.textContent)")))
    pg.wait_for_selector('#duelEnd .rift-reward', timeout=90000)
    check('rift_boss_shows_reward', pg.locator('#duelEnd .rift-reward .chip').count() >= 1, pg.inner_text('#duelEnd .rift-reward'))
    ev("closeModal();if(!state.rift){state.rift=cleanRift({zone:state.dungeon.zone,ox:0,oy:0,seed:5,cells:riftMap(5),pos:0,left:3,lv:1,log:[]})}")
    check('rift_boss_hp_persists', ev("(()=>{const R=state.rift||{};state.rift=state.rift||R;R.bossHp=30;const f=riftBossFighters()[1];return f.hp===30&&f.hpMax>30})()"))
    check('rift_weapons_by_zone', ev("Object.keys(RIFT_WEAPONS).length===7&&Object.values(RIFT_WEAPONS).flat().every(([n])=>ITEMS[n]&&ITEMS[n].slot==='무기'&&ITEMS[n].atk===10)&&!!ITEMS['분화구 열검']&&!ITEMS['화염장검']&&Object.values(RIFT_WEAPONS).flat().every(([n])=>ITEMS[n].desc.includes('균열 전리품'))"))
    check('no_near_duplicate_item_names', ev("(()=>{const m={};return Object.keys(ITEMS).every(n=>{const k=n.replace(/\\s/g,'');if(m[k])return false;m[k]=1;return true})})()"))
    check('limit_and_s_announce_pending', ev("(()=>{const c=state.character,b=[c.level,c.rank,JSON.stringify(state.titles),state.flags.annoLimit];c.level=35;state.titles=state.titles.filter(t=>t!=='한계를 넘어선');state.flags.annoLimit=undefined;awardTitles();const ok=state.flags.annoLimit==='pending';c.level=b[0];c.rank=b[1];state.titles=JSON.parse(b[2]);state.flags.annoLimit=b[3];return ok})()"))
    check('every_gear_has_equip_lines', ev("Object.keys(ITEMS).filter(n=>ITEMS[n].slot&&!ITEMS[n].petAcc&&!ITEMS[n].hidden&&!EQUIP_LINES[n]).length===0"))
    check('map_search_per_tile', ev("(()=>{const z=zoneOf('제1구역'),ti=z.terrains.findIndex(t=>t.monsters.length>1);if(ti<0)return 'skip';const t=z.terrains[ti],q=t.monsters[1].name.toLowerCase();let tot=0,inc=0;z.map.forEach((row,y)=>[...row].forEach((ch,x)=>{if(terrainIndex(ch)!==ti)return;tot++;if(tileNames(z,t,x,y,7).some(n=>n.toLowerCase().includes(q)))inc++;}));return inc>0&&inc<tot})()") in (True, 'skip'))
    check('avatar_by_uid_not_name', ev("(()=>{const ua='11111111-1111-1111-1111-111111111111',i1='data:image/png;base64,AAAA',i2='data:image/png;base64,BBBB';view.avatarsU[ua]=i1;view.avatars['동명이인']=i2;const a=avatarOf('동명이인',ua),b=avatarOf('동명이인');delete view.avatarsU[ua];delete view.avatars['동명이인'];return a.includes('AAAA')&&b.includes('BBBB')&&userAttr('x',ua).includes('data-uid')})()"))
    check('volcano_no_snow_leopard', ev("!zoneOf('제3구역').terrains.some(t=>t.monsters.some(m=>m.name==='눈표범'))"))
    check('nearby_is_same_map', ev("(()=>{const d=state.dungeon;return !!d&&locKey()===d.zone})()"))
    ev("riftExit();renderMap();renderAction()")
    check('rift_exit_back_to_tile', ev("!state.rift&&!!state.dungeon&&state.dungeon.zone==='제1구역'"))
    check('tame_title_uses_monster', ev("Object.values(ACTIONS).filter(a=>a.kind==='tame'&&!a.pet).every(a=>a.title===a.terrain.monster.name+' 길들이기')"))
    check('new_gear_and_recipes', ev("['도끼','카타나','쌍절곤','반바지','트레이너 상의','트레이너 하의','손질한 가죽','마석 펜던트','조개 방울'].every(n=>ITEMS[n]&&RECIPES.some(r=>r.out===n))&&ITEM_SETS.some(s=>s.name==='트레이너 세트')&&RECIPES.find(r=>r.out==='손질한 가죽').yield===2&&MAT_GROUPS['가죽'].includes('손질한 가죽')"))
    check('low_use_items_have_quests', ev("['사막 수박','슬라임','마석'].every(n=>QUESTS.some(q=>q.need&&q.need.name===n&&q.daily==='ws'))"))
    check('nick_only_on_owned_weapon', ev("(()=>{const n='흑요석 단검';if(!ITEMS[n])return 'skip';state.reinforce[n]=REINFORCE_RANKS.length-1;state.nicks[n]='별빛';const owned=itemEffect(n).includes('애착'),craft=itemEffect(n,true).includes('애착')||itemInfoHtml(n,undefined,true).includes('애착')||itemInfoHtml(n,undefined,true).includes('강화');state.reinforce[n]=0;const off=itemEffect(n).includes('애착');delete state.nicks[n];delete state.reinforce[n];return owned&&!craft&&!off})()"))
    check('avatar_refetch_only_on_change', ev("(()=>{const u='22222222-2222-2222-2222-222222222222',img='data:image/png;base64,CCCC';view.avatarsU[u]=img;view.avatars['옛이름']=img;view.uidName={};noteName(u,'옛이름');const keep=view.avatarsU[u]===img;noteName(u,'옛이름');const keep2=view.avatarsU[u]===img;noteName(u,'새이름');const gone=!(u in view.avatarsU)&&!('옛이름' in view.avatars);view.avatarsU[u]=img;avatarChanged([],100);const keep3=view.avatarsU[u]===img&&view.avAt===100;avatarChanged([{uid:u,name:'새이름'}],200);clearTimeout(view.avT);view.avWantU.clear();view.avWant.clear();return keep&&keep2&&gone&&keep3&&!(u in view.avatarsU)&&view.avAt===200})()"))
    ev("localStorage.setItem(STICKER_KEY,JSON.stringify({img:'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg==',x:0,y:0}));stickerRender(true)")
    gb = pg.locator('#mapSticker .stk-grip').bounding_box(); pg.mouse.move(gb['x'] + 7, gb['y'] + 7); pg.mouse.down(); pg.mouse.move(gb['x'] - 53, gb['y'] - 53, steps=4); pg.mouse.up()
    ev("document.querySelector('#mapSticker img').style.cssText='width:60px;height:60px'"); box = pg.locator('#mapSticker img').bounding_box()
    pg.mouse.move(box['x'] + 30, box['y'] + 30); pg.mouse.down(); pg.mouse.move(box['x'] + 200, box['y'] - 200, steps=4); pg.mouse.up()
    ev("A['sticker-ok']()")
    check('sticker_drag_clamped_and_saved', ev("(()=>{const v=stickerGet(),el=document.querySelector('#mapSticker');window.__st=JSON.stringify([v,el&&el.className,el&&getComputedStyle(el).pointerEvents]);return !!v&&v.s===60&&v.x===STICKER_R&&v.y===-STICKER_T&&!!el&&!el.classList.contains('editing')&&getComputedStyle(el).pointerEvents==='none'})()"), ev('window.__st'))
    ev("A['sticker-del']();closeModal()")
    check('sticker_deleted', ev("!stickerGet()&&!document.querySelector('#mapSticker')"))
    ev("closeModal();view.avatars={};viewUser('나')")
    check('avatar_zoom_uses_shown_image', ev("(()=>{const im='data:image/png;base64,QUFB';document.body.insertAdjacentHTML('beforeend','<div id=zt class=\"round-avatar\" data-act=\"avatar-zoom\" data-name=\"남남\"><img src=\"'+im+'\"></div>');A['avatar-zoom'](document.querySelector('#zt'));const z=document.querySelector('#avZoom img');const ok=!!z&&z.getAttribute('src')===im;document.querySelector('#zt').remove();document.querySelector('#avZoom')&&document.querySelector('#avZoom').remove();closeModal();return ok})()"))
    ev("window.ITEM_ASSETS={'zz_ok.png':'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAFUlEQVR42mP8z8Dwn4EIwDiqkL4KAc4/D/H0pU6xAAAAAElFTkSuQmCC'};ITEMS['목재'].icon0=ITEMS['목재'].icon;ITEMS['목재'].icon='png:zz_ok:'+ITEMS['목재'].icon0;ITEMS['돌'].icon0=ITEMS['돌'].icon;ITEMS['돌'].icon='png:zz_none:'+ITEMS['돌'].icon0;addItem('목재',1);addItem('돌',1);state.invTab='재료';renderInventory()")
    pg.wait_for_timeout(400)
    check('item_png_icon_and_fallback', ev("(()=>{const a=document.querySelector('.slot[data-item=\"목재\"] .px-icon img'),b=document.querySelector('.slot[data-item=\"돌\"]');const ok=!!a&&a.naturalWidth===16&&getComputedStyle(a).width==='32px'&&!!b&&!b.querySelector('.px-icon')&&PX_BAD.has('zz_none');window.__px=JSON.stringify([!!a,a&&a.naturalWidth,a&&a.getBoundingClientRect().width,!!b,b&&b.innerHTML.slice(0,80)]);ITEMS['목재'].icon=ITEMS['목재'].icon0;ITEMS['돌'].icon=ITEMS['돌'].icon0;renderInventory();return ok})()"), ev("window.__px"))
    check('item_png_table_valid', ev("Object.entries(ITEM_PNG).every(([n,f])=>ITEMS[n]&&/^[a-z0-9_]{1,40}$/.test(f))"))
    check('codex_sources_and_train_group', ev("(()=>{const l=codexEntries('아이템'),src=itemSources();return l.filter(e=>/훈련용/.test(e.name)).length===1&&l.some(e=>e.name==='훈련용 무기')&&!!src['열수 뱀장어']&&Object.values(RIFT_WEAPONS).flat().every(([n])=>src[n])&&WEAPON_NAMES.every(n=>src[n])})()"))
    check('single_use_mats_have_more_uses', ev("['사탕무','협곡 보리','설원 순무','사막 수박','초콜릿','광물 코어'].every(n=>RECIPES.filter(r=>r.mats[n]).length+QUESTS.filter(q=>q.need&&q.need.name===n).length>=2)&&['수박 화채','보리 순무죽','초코 보리 쿠키','순무 샐러드'].every(n=>ITEMS[n]&&ITEMS[n].use&&RECIPES.some(r=>r.out===n))"))
    ev("closeModal();state.friends=['메일친구'];view.friendUid={'메일친구':'33333333-3333-3333-3333-333333333333'};view.avatarsU['33333333-3333-3333-3333-333333333333']='data:image/png;base64,QUFB';receiveServerMail('메일친구','안녕','본문',[],'s990001');receiveServerMail('교환 · 메일친구','교환 성사','x',[['목재',1]],'s990002');view.mailOpen=null;openMail()")
    check('mail_shows_sender_avatar', ev("(()=>{const f=document.querySelectorAll('#modalBody .mail-row .mail-face img').length,sys=[...document.querySelectorAll('#modalBody .mail-row')].some(r=>!r.querySelector('.mail-face'));return f>=1&&sys})()"))
    ev("viewUser('메일친구','33333333-3333-3333-3333-333333333333')"); pg.wait_for_timeout(100)
    has_back = ev("!!document.querySelector('#modalActions [data-act=\"user-back\"]')"); ev("A['user-back']()")
    check('profile_back_returns_to_mail', has_back and ev("!!document.querySelector('#modalBody .mail-row')"))
    ev("openFriends(true);viewUser('메일친구','33333333-3333-3333-3333-333333333333')"); pg.wait_for_timeout(100); ev("A['user-back']()")
    check('profile_back_returns_to_friends', ev("!!document.querySelector('#friendList')"))
    ev("closeModal();viewUser('메일친구')")
    check('profile_no_back_when_direct', ev("!document.querySelector('#modalActions [data-act=\"user-back\"]')")); ev("closeModal()")
    ev("closeModal();state.profileEditAt=0;state.character.age=30;state.character.abilityDesc='헉, 지금 내가 보이세요~?';openProfile();A['profile-edit']()"); pg.wait_for_timeout(80)
    pg.fill('#cAge', '22세'); pg.fill('#cAbilityDesc', '지금 내가 보이세요~?'); ev("A['char-save']()"); pg.wait_for_timeout(200)
    check('profile_age_text_and_desc_saved', ev("state.character.age===22&&state.character.abilityDesc==='지금 내가 보이세요~?'"), ev("[state.character.age,state.character.abilityDesc]"))
    ev("state.profileEditAt=0;openProfile();A['profile-edit']()"); pg.wait_for_timeout(80); pg.fill('#cAge', ''); ev("A['char-save']()"); pg.wait_for_timeout(200)
    check('profile_empty_age_keeps_old', ev("state.character.age===22"))
    ev("closeModal();state.location='개인실';state.petActive=-1;state.pets=[{id:Object.keys(PET_SPECIES)[0],bond:10,lv:1},{id:Object.keys(PET_SPECIES)[1],bond:10,lv:1},{id:Object.keys(PET_SPECIES)[2],bond:10,lv:1}];state.petBowl={};addItem(PET_FOOD,2);openPetSendAll()"); pg.wait_for_timeout(80)
    ev("A['pet-send-all-do']()")
    check('pet_send_all_until_food_runs_out', ev("state.pets.filter(p=>p.exp).length===2&&countItem(PET_FOOD)===0&&state.pets.every(p=>!p.exp||p.exp.zone===view.expZone)"), ev("state.pets.map(p=>!!p.exp)"))
    ev("closeModal();state.pets=[];state.location='본부'")
    check('small_avatar_never_overwrites_big', ev("(()=>{const src=String(syncMyAvatar);return src.includes('w >= AV_BIG_MIN')&&src.includes('avatarBigUid')})()"))
    check('new_d_weapons', ev("['전술 산탄총','전격 너클','강철 할버드','복합 장궁'].every(n=>ITEMS[n]&&ITEMS[n].atk===9&&ITEMS[n].slot==='무기'&&EQUIP_LINES[n])&&new Set(['전술 산탄총','전격 너클','강철 할버드','복합 장궁','돌격소총'].map(n=>Object.keys(ITEMS[n].mods)[0])).size===5"))
    ev("closeModal();travelTo&&0;state.location='본부';state.dungeon=null;state.equipment['무기']='훈련용 검';addItem('화강암 망치',1);addItem('가죽 장갑',3);addItem('구리 창',1);state.reinforce={'화강암 망치':5};state.reinforceXp={};state.nicks={'화강암 망치':'돌주먹'}")
    check('feed_rejects_below_a', ev("typeof reinforceFeed('구리 창',[['가죽 장갑',1]])==='string'"))
    r = ev("(()=>{const need=REINFORCE_XP[0],x=feedXp('가죽 장갑');const r=reinforceFeed('화강암 망치',[['가죽 장갑',3]]);return [typeof r==='object',reinforceXpOf('화강암 망치')===3*x||reinforceLv('화강암 망치')>5,countItem('가죽 장갑')]})()")
    check('feed_adds_xp_and_consumes', r[0] and r[1] and r[2] == 0, r)
    check('feed_levels_up_to_s', ev("(()=>{state.reinforceXp['화강암 망치']=REINFORCE_XP[0]-1;addItem('가죽 장갑',1);const r=reinforceFeed('화강암 망치',[['가죽 장갑',1]]);return r.lv===6&&reinforceBonus('화강암 망치')===REINFORCE_BONUS[6]&&canNick('화강암 망치')})()"))
    check('reinforce_stops_at_a', ev("(()=>{state.money=99999;state.reinforce['구리 창']=5;return typeof reinforceItem('구리 창',()=>0)==='string'&&reinforceLv('구리 창')===5})()"))
    check('transfer_moves_all', ev("(()=>{state.money=1000;delete state.reinforce['구리 창'];state.enchants['화강암 망치']={k:'str',v:1,n:1};const r=transferWeapon('화강암 망치','구리 창');return typeof r==='object'&&reinforceLv('구리 창')===6&&wbaseOf('구리 창')==='화강암 망치'&&itemAtk('구리 창')===ITEMS['화강암 망치'].atk&&weaponGrade('구리 창')===weaponGrade('화강암 망치')&&countItem('화강암 망치')===0&&!reinforceLv('화강암 망치')&&nickOf('구리 창')==='돌주먹'&&!!state.enchants['구리 창']&&state.money===1000-TRANSFER_COST})()"))
    check('transfer_training_to_rifle_grade', ev("(()=>{state.money=1000;addItem('돌격소총',1);addItem('훈련용 창',1);const r=transferWeapon('돌격소총','훈련용 창');const ok=typeof r==='object'&&weaponGrade('훈련용 창')==='D'&&itemAtk('훈련용 창')===9&&countItem('돌격소총')===0&&JSON.stringify(itemMods('훈련용 창'))===JSON.stringify(ITEMS['돌격소총'].mods);changeEquipment&&0;const s={...createDefaultState(),wbase:{'훈련용 창':'돌격소총','가죽 장갑':'돌격소총','훈련용 검':'없는템'}};hardenState(s);return ok&&JSON.stringify(s.wbase)==='{\"훈련용 창\":\"돌격소총\"}'})()"))
    _tp = ev("(()=>{state.money=2000;state.wbase={};addItem('수정 너클',1);addItem('카타나',1);state.reinforce['수정 너클']=5;state.nicks['수정 너클']='주먹';state.enchants['수정 너클']={k:'luk',v:2,n:1};state.equipment['무기']='수정 너클';removeItem('수정 너클',1);const r1=transferWeapon('수정 너클','카타나',{rank:true});const a=typeof r1==='object'&&reinforceLv('카타나')===5&&nickOf('카타나')==='주먹'&&!reinforceLv('수정 너클')&&!!state.enchants['수정 너클']&&wbaseOf('카타나')==='카타나'&&state.equipment['무기']==='수정 너클';const r2=transferWeapon('수정 너클','카타나',{ench:true});const b=typeof r2==='object'&&state.enchants['카타나'].k==='luk'&&!state.enchants['수정 너클'];const r3=transferWeapon('수정 너클','카타나',{base:true});const c=typeof r3==='string';state.equipment['무기']='훈련용 검';addItem('수정 너클',1);const r4=transferWeapon('수정 너클','카타나',{base:true});const d=typeof r4==='object'&&wbaseOf('카타나')==='수정 너클'&&reinforceLv('카타나')===5&&countItem('수정 너클')===0;const e=typeof transferWeapon('카타나','수정 너클',{})==='string';return [a,b,c,d,e].join()})()")
    check('transfer_pick_options', _tp=='true,true,true,true,true', _tp)
    check('inherited_weapon_desc_shows_current', ev("(()=>{const b=[JSON.stringify(state.wbase),JSON.stringify(state.reinforce)];state.wbase={'훈련용 검':'돌격소총'};state.reinforce={'훈련용 검':5};const t=itemTip('훈련용 검'),f=itemInfoHtml('훈련용 검',undefined,true),o=itemLines('훈련용 검',true)[0];state.wbase=JSON.parse(b[0]);state.reinforce=JSON.parse(b[1]);return t.startsWith('등급 D · 공격력 +23')&&t.includes('돌격소총의 성능 계승')&&!t.includes('등급 F')&&f.includes('등급 F · 공격력 +3')&&o.startsWith('등급 F')})()"))
    check('ash_wolf_wild_pet', ev("(()=>{const sp=PET_SPECIES['어린 재 늑대'],t=DANGER_ZONES[2].terrains.find(x=>x.name==='화산재 평원');return !!sp&&sp.name==='새끼 재 늑대'&&sp.wild&&sp.zone==='제3구역'&&!!t.tameId2&&ACTIONS[t.tameId2].pet==='어린 재 늑대'&&t.monsters.some(m=>m.name==='재 늑대'&&m.kind==='이능 몬스터')})()"))
    check('bag_upgrade_updates_money_ui', ev("(()=>{state.location='본부';state.dungeon=null;state.money=5000;state.bagPlus=0;renderProfile();openEnhance();const m0=document.querySelector('#money').textContent;A['bag-up']();const t=document.body.innerText;closeModal();const ok=document.querySelector('#money').textContent===state.money.toLocaleString()&&document.querySelector('#money').textContent!==m0;state.bagPlus=0;return ok})()"))
    check('bag_upgrade', ev("(()=>{state.location='본부';state.dungeon=null;state.money=1000;state.bagPlus=0;const c0=bagCapacity();const r=bagUpgrade();const ok=typeof r==='object'&&bagCapacity()===c0+1&&state.money===1000-bagPlusCost(0);state.bagPlus=BAG_PLUS_MAX;const e=typeof bagUpgrade()==='string';const s={...createDefaultState(),bagPlus:999};hardenState(s);state.bagPlus=0;return ok&&e&&s.bagPlus===BAG_PLUS_MAX})()"))
    _ff = ev("""(()=>{const S=FISH_FEST.start,E=FISH_FEST.end;FISH_FEST.start=Date.now()-60000;FISH_FEST.end=Date.now()+3600000;const z=DANGER_ZONES.find(x=>FISH_SPOTS[x.id]),sp=FISH_SPOTS[z.id];state.location=z.id;state.dungeon=null;enterDungeon(z.id);state.dungeon.x=sp.x;state.dungeon.y=sp.y;state.ffest=null;
      const g=currentGroups().flatMap(x=>x.items).includes('낚시대회');const j=fishFestJoin();const fish=festFishes()[0];addItem(fish,3);state.money=0;
      const c=fishFestCatch([[fish,FISH_SIZE[fish][0]+1]]);const d=fishFestDeliver([[fish,2]]);const f=fishFest();
      const ok=g&&!j&&c&&typeof d==='object'&&d.n===2&&f.sent===2&&f.kinds.length===1&&f.q.length===1&&countItem(fish)===1&&state.money===ITEMS[fish].sell*2;
      const s2={...createDefaultState(),ffest:JSON.parse(JSON.stringify(f))};hardenState(s2);const keep=s2.ffest&&s2.ffest.sent===2&&s2.ffest.q.length===1&&s2.ffest.best.n===fish;
      state.dungeon.x=sp.x+50;const away=typeof fishFestDeliver([[fish,1]])==='string';
      FISH_FEST.start=S;FISH_FEST.end=E;const closed=typeof fishFestJoin()==='string';const t=TITLE_DEFS.filter(x=>Object.values(FISH_FEST.titles).includes(x[0])).length===3;
      leaveDungeon();state.location='본부';state.dungeon=null;state.ffest=null;return [ok,keep,away,closed,t].join()})()""")
    check('fish_fest_flow', _ff == 'true,true,true,true,true', _ff)
    _fs = ev("""(()=>{const S=FISH_FEST.start,E=FISH_FEST.end;state.ffest={id:FISH_FEST.id,joined:true,synced:true,best:null,bestSent:0,sent:3,kinds:['붕어'],q:[],awards:[],done:false};const m0=state.money,t0=state.tickets|0,n0=state.mail.length;
      const r=fishFestSettle({big:2,sent:12,kinds:null});const ok=r.titles.length===1&&r.titles[0]===FISH_FEST.titles.big&&r.top&&state.money===m0+FISH_FEST.rewards.join.cr+FISH_FEST.rewards.top.cr&&(state.tickets|0)===t0+FISH_FEST.rewards.join.tickets+FISH_FEST.rewards.top.tickets&&state.mail.length===n0+2;
      awardTitles();const tt=state.titles.includes(FISH_FEST.titles.big);const again=fishFestSettle({big:1})===null;
      state.ffest={id:FISH_FEST.id,joined:true,synced:true,best:null,bestSent:0,sent:0,kinds:[],q:[],awards:[],done:false};const m1=state.money;const r2=fishFestSettle({});const only=!r2.top&&!r2.titles.length&&state.money===m1+FISH_FEST.rewards.join.cr;
      FISH_FEST.test=true;state.ffest.done=false;const m2=state.money;const r3=fishFestSettle({big:1});const test=r3.test&&state.money===m2;delete FISH_FEST.test;
      state.ffest=null;state.titles=state.titles.filter(x=>x!==FISH_FEST.titles.big);return [ok,tt,again,only,test].join()})()""")
    check('stat_scale_item', ev("(()=>{const p0=state.statPoints|0;addItem('각성의 비늘',2);const ok=useItem('각성의 비늘',2)&&state.statPoints===p0+2&&countItem('각성의 비늘')===0;state.statPoints=p0;return ok&&itemEffect('각성의 비늘').includes('스테이터스 포인트')})()"))
    check('fish_fest_rewards', _fs == 'true,true,true,true,true', _fs)
    _fu = ev("""(()=>{const S=FISH_FEST.start,E=FISH_FEST.end;FISH_FEST.start=Date.now()-60000;FISH_FEST.end=Date.now()+3600000;const z=DANGER_ZONES.find(x=>FISH_SPOTS[x.id]),sp=FISH_SPOTS[z.id];state.location=z.id;enterDungeon(z.id);state.dungeon.x=sp.x;state.dungeon.y=sp.y;state.ffest=null;
      openFishFest();const a=!!document.querySelector('[data-act="ff-join"]:not([disabled])');A['ff-join']();addItem(festFishes()[0],2);openFishFest();const b=document.querySelectorAll('.ff-q').length>=1;view.ffTab='순위';openFishFest();const c=document.querySelectorAll('.choice-label').length>=3;
      closeModal();FISH_FEST.start=S;FISH_FEST.end=E;leaveDungeon();state.location='본부';state.dungeon=null;state.ffest=null;return [a,b,c].join()})()""")
    check('fish_fest_ui', _fu == 'true,true,true', _fu)
    check('second_tab_stops_old_tab', ev("(()=>{const before=localStorage.getItem(SAVE_KEY);localStorage.setItem(TAB_KEY,JSON.stringify({id:'othertab',t:Date.now()+1000}));state.money+=7;flushSave();const stopped=window.__noSave===true&&!!document.querySelector('#tabLock')&&localStorage.getItem(SAVE_KEY)===before;document.querySelector('#tabLock').remove();window.__noSave=false;window.__locked=false;state.money-=7;tabClaim();flushSave();return stopped})()"))
    check('raccoon_crayfish_pets', ev("(()=>{const ok=(z,t,id)=>{const T=DANGER_ZONES.find(x=>x.id===z).terrains.find(x=>x.name===t);return !!PET_SPECIES[id]&&PET_SPECIES[id].wild&&ACTIONS[T.tameId2]&&ACTIONS[T.tameId2].pet===id};const noMon=!DANGER_ZONES.some(z=>z.terrains.some(t=>t.monsters.some(m=>m.name.includes('너구리'))));return ok('제1구역','호수','둥실 너구리')&&ok('제4구역','협곡 강','협곡 가재')&&noMon})()"))
    _x = ev("""(()=>{const f0=JSON.stringify(state.flags);const t=Date.parse('2026-12-25T12:00:00+09:00');delete state.flags.gift_xmas2026;delete state.flags.gift_ny2027;const n0=state.mail.length;const g=seasonGifts(t);const again=seasonGifts(t).length===0;const m=state.mail.find(x=>x.sid==='gift_xmas2026');
      const ok1=g.length===1&&again&&!!m&&m.items.length===4&&state.mail.length===n0+1;const g2=seasonGifts(Date.parse('2027-01-02T09:00:00+09:00'));const g3=seasonGifts(Date.parse('2027-02-01T09:00:00+09:00'));const ok2=g2.length===1&&g3.length===0;
      const e=claimMail(m.id);const ok3=!e&&countItem('산타 모자')>=1&&countItem('크리스마스 선물')>=1;
      state.pets=[{id:Object.keys(PET_SPECIES)[0],bond:10,lv:1}];const s0={...createDefaultState(),pets:[{id:Object.keys(PET_SPECIES)[0],bond:10,lv:1,hat:1,hatOn:true}]};hardenState(s0);
      const h=putPetHat(0);const ok4=!h&&state.pets[0].hat===1&&state.pets[0].hatOn&&typeof putPetHat(0)==='string'&&!togglePetHat(0)&&!state.pets[0].hatOn&&s0.pets[0].hat===1&&s0.pets[0].hatOn===true;
      state.pets[0].hatOn=true;openPets&&openPets();const shown=!!document.querySelector('.pet-hat');closeModal();
      addItem('떡국',1);const st0=state.stats.wil;const r=eatStatUp('떡국','wil');const ok5=!r&&state.stats.wil===st0+1&&countItem('떡국')===0&&typeof eatStatUp('떡국','wil')==='string';state.stats.wil=st0;
      state.pets=[];state.flags=JSON.parse(f0);return [ok1,ok2,ok3,ok4,shown,ok5].join()})()""")
    check('xmas_newyear_gifts_hat_ricecake', _x == 'true,true,true,true,true,true', _x)
    _l = ev("""(()=>{const c=state.character,f=JSON.stringify(state.flags),r=c.rank,l=c.level;state.flags.cap35=false;state.flags.cap40=false;c.rank='S';const a=levelCap()===LEVEL_CAP_BASE&&nextPromo().id==='limit_35';state.flags.cap35=true;const b=levelCap()===LIMIT_CAP1;const d=nextPromo()&&nextPromo().id==='limit_40';state.flags.cap40=true;const e=levelCap()===40&&MAX_LEVEL===40&&nextPromo()===null;
      const s0={...createDefaultState(),character:{...c,level:40},flags:{cap35:true}};hardenState(s0);const g=s0.character.level===35;const t=TITLE_DEFS.some(x=>x[0]==='벽 너머의 존재');state.flags=JSON.parse(f);c.rank=r;c.level=l;return [a,b,d,e,g,t].join()})()""")
    check('limit_break_40', _l == 'true,true,true,true,true,true', _l)
    check('dm_tab_offline', ev("(()=>{state.settings.chatTabs['1:1']=true;state.chatTab='1:1';renderChat();const ok=!!document.querySelector('[data-chat=\"1:1\"]')&&document.querySelector('#chatFeed').innerText.includes('로그인')&&document.querySelector('#chatForm').classList.contains('hidden');state.chatTab='월드';renderChat();return ok})()"))
    check('beacon_sets_zone_location', ev("(()=>{state.dungeon=null;state.location='본부';const n='제1구역 캠프 신호기';if(!ITEMS[n])return 'skip';addItem(n,1);const e=useBeacon(n,0);const ok=!e&&state.location==='제1구역'&&!!state.dungeon;state.location='이동장치';renderMapHead();const fixed=state.location==='제1구역'&&document.querySelector('#mapLocation').textContent===LOCATIONS['제1구역'].name&&document.querySelector('.map-panel').dataset.tone!=='safe';leaveDungeon();state.location='본부';state.dungeon=null;return ok&&fixed})()"))
    check('reinforce_xp_survives_sanitize', ev("(()=>{const s={...createDefaultState(),reinforce:{'구리 창':6,'훈련용 검':2},reinforceXp:{'구리 창':123,'훈련용 검':50}};hardenState(s);return s.reinforceXp['구리 창']===123&&!s.reinforceXp['훈련용 검']})()"))
    ev("openEnhance();A['enh-tab']({dataset:{tab:'계승'}})")
    check('enhance_transfer_tab_renders', ev("!!document.querySelector('#tfFrom')&&!!document.querySelector('[data-act=\"transfer-ask\"]')"))
    ev("A['enh-tab']({dataset:{tab:'강화'}});openFeed('구리 창')")
    check('feed_modal_renders', ev("document.querySelectorAll('.feed-q').length>=1"))
    ev("closeModal();state.reinforce={};state.reinforceXp={};state.nicks={};state.enchants={};state.wbase={}")
    _ut = ev("(()=>{state.enchants={'가죽 장갑':{k:'str',v:2,n:3}};state.reinforce={'카타나':6};state.nicks={'카타나':'바람'};state.wbase={'카타나':'돌격소총'};state.reinforceXp={'카타나':40};addItem('가죽 장갑',1);addItem('카타나',1);const rows=withTags([['가죽 장갑',1],['카타나',1],['목재',2]]);const ok1=rows[0][3]&&rows[0][3].e.v===2&&rows[1][3].r===6&&rows[1][3].w==='돌격소총'&&rows[1][3].k==='바람'&&rows[2].length===2;const tags=JSON.parse(JSON.stringify(rows));removeItem('가죽 장갑',countItem('가죽 장갑'));removeItem('카타나',countItem('카타나'));state.storage={};dropUpIfGone('가죽 장갑');dropUpIfGone('카타나');const gone=!state.enchants['가죽 장갑']&&!state.reinforce['카타나']&&!state.wbase['카타나'];receiveServerMail('친구','선물','',tags,'s777');const m=state.mail.find(x=>x.sid==='s777');const kept=!!(m.items[1][3]&&m.items[1][3].r===6);const e=claimMail(m.id);const ok2=!e&&state.enchants['가죽 장갑'].v===2&&reinforceLv('카타나')===6&&wbaseOf('카타나')==='돌격소총'&&nickOf('카타나')==='바람';const bad=cleanItemList([['카타나',1,'',{r:99,w:'없는무기',k:'<x>'}]])[0];const ok3=bad[3].r===REINFORCE_MAX&&!bad[3].w;state.enchants={};state.reinforce={};state.nicks={};state.wbase={};state.reinforceXp={};return [ok1,gone,kept,ok2,ok3].join()})()")
    check('upgrade_tags_follow_items', _ut == 'true,true,true,true,true', _ut)
    check('upgrade_tag_keeps_own_if_same_name', ev("(()=>{state.enchants={'가죽 장갑':{k:'luk',v:1,n:1}};const r=applyUpTag('가죽 장갑',{e:{k:'str',v:5,n:1}});const ok=!r&&state.enchants['가죽 장갑'].k==='luk';state.enchants={};return ok})()"))
    check('other_equip_shows_weapon_nick', ev("(()=>{const h=otherEquipHtml({'무기':'훈련용 검'},'남','<b>별빛</b>');const h2=otherEquipHtml({},'남','별빛');return h.includes('data-tip-title=\"b별빛/b\"')&&h.includes('애착이 담긴 무기')&&!h2.includes('별빛')})()"))
    ev("state.titles.push('강함의 증표');state.character.title='강함의 증표'")
    ev("view.duelInv=null;duelInvChip();stopDuelTimers();state.duelBets[999]={won:true,cr:20,items:[],lost:'',at:Date.now(),done:false};state.duelEscrow={room:5,bet:{cr:60},at:Date.now()};state.locks=['목재']")
    ev("save()"); pg.reload(); pg.wait_for_timeout(300)
    check('old_title_renamed_on_load', ev("state.character.title===\"I'm always angry.\"&&state.titles.includes(\"I'm always angry.\")"))
    check('duel_bets_survive_reload', ev("!!(state.duelBets&&state.duelBets[999]&&state.duelBets[999].cr===20&&state.duelEscrow&&state.duelEscrow.bet.cr===60&&isLocked('목재'))"))
    check('reload_keeps_save_no_load_error', ev("state.created===true&&!localStorage.getItem(SAVE_KEY+'-backup')"))  # 불러오기 오류(TDZ 등)로 세이브가 초기화되지 않는다
    check('no_js_errors', not errs, errs)
    b.close()
print(json.dumps({'FAILED': FAIL, 'checks': N[0]}, ensure_ascii=False))
