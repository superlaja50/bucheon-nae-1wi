(function(){
  var $=function(s,c){return (c||document).querySelector(s)};
  var $$=function(s,c){return [].slice.call((c||document).querySelectorAll(s))};
  var STATUS_KO={danger:'종료 의심',warn:'변동 주의',note:'예약제',ok:'안심'};

  /* ── 1. 업종 페이지 상태 필터 ── */
  var bar=$('[data-filterbar]');
  if(bar){
    var btns=$$('.fbtn',bar);
    var rows=$$('[data-status]');
    var cnt=$('[data-fcount]');
    var apply=function(f){
      var shown=0;
      rows.forEach(function(r){
        var ok=(f==='all'||r.getAttribute('data-status')===f);
        r.classList.toggle('is-hidden', !ok);
        if(ok) shown++;
      });
      btns.forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-filter')===f?'true':'false'); });
      if(cnt) cnt.textContent='표시 중 '+shown+'곳'+(shown?'':' — 이 조건에 해당하는 업체가 없습니다. ‘전체’를 눌러 보세요.');
    };
    btns.forEach(function(b){ b.addEventListener('click', function(){ apply(b.getAttribute('data-filter')); }); });
    apply('all');
  }

  /* ── 2. 첫 화면 업종·업체 찾기 (v4) ──
     · 업종 60개 + 대표 업체 60곳(4주 1위)은 첫 HTML에서 즉시 검색
     · 업체 3,030곳 전체 색인은 경량 형식(약 105KB)을 조용히 불러와 도착하면 자동으로 덧붙임
     · 응답 지연 경고 문구를 띄우지 않는다 */
  var q=$('#catsearch');
  if(q){
    var crows=$$('#fields .catrow');
    var ccnt=$('#catcount'), st=$('#qfstatus'), res=$('#qfresults'), more=$('#qfmore'), clear=$('#qfclear');
    var catsDom=crows.map(function(r){
      var a=r.querySelector('.cname'), tb=r.querySelector('.ctop b'), cn=r.querySelector('.ctop .cn');
      return {n:a?a.textContent:'', u:a?a.getAttribute('href'):'',
              top:tb?tb.textContent:'', tu:r.getAttribute('data-top-href')||'', ts:r.getAttribute('data-top-status')||'',
              cn:cn?cn.textContent:''};
    });
    var norm=function(s){ return (s||'').toLowerCase().replace(/\s+/g,''); };
    var setStatus=function(txt,cls){ if(!st) return; st.textContent=txt||''; st.className='qf-status'+(cls?' '+cls:''); };
    var IDLE_HINT='업종 이름 60개는 지금 바로 거릅니다 — 대표 업체 60곳도 바로 나오고, 업체 3,030곳 전체 색인은 준비되는 대로 자동으로 붙습니다.';
    var index=null, ents=null, indexState='idle';
    var flat=function(j){
      var arr=[], gs=(j&&j.g)||[];
      for(var gi=0;gi<gs.length;gi++){
        var g=gs[gi], key=g.k||'', rws=g.e||[];
        for(var i=0;i<rws.length;i++){
          var r=rws[i], nm=r[0], link=r[1]||'', code=r[2], url;
          if(link==='e') url='e/'+nm.replace(/ /g,'-')+'-gg-bucheon/index.html';
          else if(link.indexOf('e:')===0) url='e/'+link.slice(2)+'/index.html';
          else if(link==='a') url='c/'+key+'/index.html#'+nm.replace(/ /g,'-')+'-gg-bucheon';
          else if(link.indexOf('a:')===0) url='c/'+key+'/index.html#'+link.slice(2);
          else url='c/'+key+'/index.html';
          arr.push([nm, gi, url, (typeof code==='number')?code:0]);
        }
      }
      return arr;
    };
    var li=function(href,title,meta){
      var el=document.createElement('li');
      var a=document.createElement('a'); a.setAttribute('href',href);
      var b=document.createElement('b'); b.textContent=title;
      var m=document.createElement('span'); m.className='rmeta'; m.textContent=meta;
      a.appendChild(b); a.appendChild(m); el.appendChild(a); return el;
    };
    var slowT=null;
    var startLoad=function(){
      if(indexState!=='idle') return;
      indexState='loading';
      slowT=setTimeout(function(){
        if(indexState==='loading'){
          indexState='slow';
          if((q.value||'').trim()) run();
          else setStatus(IDLE_HINT);
        }
      }, 8000);
      fetch(q.getAttribute('data-index')||'assets/search-index.json')
        .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
        .then(function(j){
          clearTimeout(slowT);
          index=j; ents=flat(j); indexState='ready';
          if((q.value||'').trim()) run();
          else setStatus('업체 '+(j.n||ents.length).toLocaleString()+'곳 색인 준비됨 — 업종 60개와 함께 이름으로 바로 찾습니다.');
        })
        .catch(function(e){
          clearTimeout(slowT);
          indexState='error';
          var why=(e&&e.name==='AbortError')?'응답 시간 초과':((e&&e.message)||'네트워크 오류');
          if((q.value||'').trim()) run();
          else setStatus('업체 색인을 불러오지 못했습니다('+why+') — 업종 이름 60개는 그대로 검색되고, 아래 목록에서 업체를 찾을 수 있습니다.','is-warn');
        });
    };
    var run=function(){
      var raw=(q.value||'').trim(), t=norm(raw);
      if(clear) clear.hidden=!raw;
      var n=0;
      crows.forEach(function(r){
        var hay=norm(r.getAttribute('data-q')||r.textContent);
        var ok=!t||hay.indexOf(t)>-1;
        r.classList.toggle('is-hidden',!ok); if(ok) n++;
      });
      $$('#fields .group').forEach(function(g){ g.classList.toggle('is-hidden', !g.querySelector('.catrow:not(.is-hidden)')); });
      if(ccnt) ccnt.textContent=(raw?'목록에서 걸러진 업종 ':'전체 ')+n+'개 업종'+(raw&&!n?' — 다른 낱말로 찾아보세요':'');
      if(!res) return;
      while(res.firstChild) res.removeChild(res.firstChild);
      if(more) more.textContent='';
      if(!t){
        res.hidden=true;
        if(indexState==='ready') setStatus('업체 '+(index.n||0).toLocaleString()+'곳 색인 준비됨 — 업종 60개와 함께 이름으로 바로 찾습니다.');
        else if(indexState==='error') setStatus('업체 색인을 불러오지 못했습니다 — 업종 이름 60개는 그대로 검색되고, 아래 목록에서 업체를 찾을 수 있습니다.','is-warn');
        else setStatus(IDLE_HINT);
        return;
      }
      res.hidden=false;
      var shown=0;
      catsDom.forEach(function(c){ if(shown<6 && norm(c.n).indexOf(t)>-1){ res.appendChild(li(c.u,c.n,'업종')); shown++; } });
      var eShown=0;
      if(ents){
        for(var i=0;i<ents.length && eShown<12;i++){
          var e=ents[i];
          if(norm(e[0]).indexOf(t)>-1){
            res.appendChild(li(e[2], e[0], (catsDom[e[1]]?catsDom[e[1]].n:'')+(STATUS_KO[e[3]]?(' · '+STATUS_KO[e[3]]):'')));
            eShown++;
          }
        }
      } else {
        for(var k=0;k<catsDom.length && eShown<12;k++){
          var c=catsDom[k];
          if(c.top && norm(c.top).indexOf(t)>-1){
            res.appendChild(li(c.tu||c.u, c.top, c.n+' · 대표 1위'+(STATUS_KO[c.ts]?(' · '+STATUS_KO[c.ts]):'')));
            eShown++;
          }
        }
      }
      if(more && n) more.innerHTML='<a href="#fields">아래 60개 업종 목록에서 '+n+'개 업종 보기 ↓</a>';
      if(indexState==='ready'){
        if(!shown && !eShown) setStatus('‘'+raw+'’에 해당하는 업종·업체가 없습니다. 다른 낱말로 찾아보세요 (예: 캠핑장, 소아과, 꽃집).','is-warn');
        else setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 · 업체 '+eShown+'곳');
      } else if(indexState==='error'){
        if(!shown && !eShown) setStatus('‘'+raw+'’에 해당하는 업종·대표 업체가 없습니다. 업체 색인을 불러오지 못해 전체 업체 이름은 찾지 못했습니다.','is-warn');
        else setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 · 대표 업체 '+eShown+'곳 (전체 색인은 불러오지 못했습니다)','is-warn');
      } else if(indexState==='slow' || indexState==='loading'){
        if(!shown && !eShown) setStatus('‘'+raw+'’에 해당하는 업종이 목록에 없습니다. 대표 업체 60곳에도 없습니다 — 전체 업체 색인이 붙으면 자동으로 다시 찾아 드립니다.');
        else setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 · 대표 업체 '+eShown+'곳 (전체 3,030곳 색인이 붙으면 자동으로 더 찾아 드립니다)');
      } else {
        if(!shown && !eShown) setStatus('‘'+raw+'’에 해당하는 업종·업체가 없습니다. 다른 낱말로 찾아보세요 (예: 캠핑장, 소아과, 꽃집).','is-warn');
        else setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 · 업체 '+eShown+'곳');
      }
    };
    q.addEventListener('input', function(){ startLoad(); run(); });
    q.addEventListener('focus', function(){ startLoad(); });
    if(clear) clear.addEventListener('click', function(){ q.value=''; run(); q.focus(); });
    if((q.value||'').trim()){ startLoad(); run(); } else { setStatus(IDLE_HINT); }
    startLoad();
  }

  /* ── 3. 자료 상태(fetch_status.json) — 조용한 확인·실패 안내 ── */
  var ds=$$('[data-fetchstatus]');
  if(ds.length && typeof fetch==='function'){
    var week=ds[0].getAttribute('data-week')||'';
    var url=ds[0].getAttribute('data-status-url')||'data/fetch_status.json';
    var base='마지막으로 받은 판('+week+') 기준 화면을 그대로 보여 줍니다.';
    var fmt=function(s){ if(!s) return '기록 없음'; return String(s).replace('T',' ').replace(/\+\d\d:\d\d$|Z$/,'')+' UTC'; };
    var render=function(txt,cls){ ds.forEach(function(el){ el.textContent=txt; el.className='datastatus'+(cls?' '+cls:''); }); };
    var sT=setTimeout(function(){ render('자료 상태 확인이 늦어지고 있습니다. '+base,'is-slow'); }, 8000);
    var ctrl2=(typeof AbortController!=='undefined')?new AbortController():null;
    var rT=setTimeout(function(){ if(ctrl2) ctrl2.abort(); }, 12000);
    fetch(url, ctrl2?{signal:ctrl2.signal}:undefined)
      .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
      .then(function(j){
        clearTimeout(sT); clearTimeout(rT);
        if(j && j.ok===false){
          render('주의 — GenRank.com API에서 새 자료를 받지 못해 '+base+' (오류: '+(j.error||'응답 없음')+')','is-warn');
        } else {
          render('자료 상태 정상 · '+(j.week_start||week)+' 판 · 마지막 갱신 '+fmt(j.last_success)+' (data/fetch_status.json)');
        }
      })
      .catch(function(e){
        clearTimeout(sT); clearTimeout(rT);
        var why=(e&&e.name==='AbortError')?'응답 시간 초과(12초)':((e&&e.message)||'네트워크 오류');
        render('자료 상태 파일(data/fetch_status.json)을 확인하지 못했습니다('+why+'). '+base,'is-warn');
      });
  }

  /* ── 4. v4 실행 카드 — 직접 확인 기록(localStorage) · 캘린더(.ics) ── */
  var actData=null;
  var adEl=$('#actdata');
  if(adEl){ try{ actData=JSON.parse(adEl.textContent); }catch(e){ actData=null; } }
  var KSB='grb.v4.check.';
  var storeOK=true;
  var storeGet=function(k){ try{ var s=localStorage.getItem(k); return s?JSON.parse(s):null; }catch(e){ storeOK=false; return null; } };
  var storeSet=function(k,v){ try{ localStorage.setItem(k, JSON.stringify(v)); return true; }catch(e){ storeOK=false; return false; } };
  var pad2=function(n){ return (n<10?'0':'')+n; };
  var hhmm=function(d){ return pad2(d.getHours())+':'+pad2(d.getMinutes()); };
  var nowHint=function(){
    var d=new Date(), day=d.getDay(), h=d.getHours();
    var t='지금 '+hhmm(d)+' · ';
    if(day===0) return t+'일요일 — 오늘은 대부분 휴무입니다. 내일(월) 오전 9시 알림으로 받아 두세요.';
    if(day===6){
      if(h<9) return t+'토요일 오전 9시 전 — 토요일 진료·영업 여부를 먼저 확인하세요.';
      if(h<18) return t+'토요일 — 주말 영업·진료 시간이 평일과 다를 수 있습니다. 첫 질문은 ‘토요일·일요일에 진료하나요?’입니다.';
      return t+'토요일 저녁 6시 이후 — 영업이 끝났을 수 있습니다. 월요일 오전 9시 알림으로 받아 두세요.';
    }
    if(h<9) return t+'오전 9시 전 — 이른 시간이라 연결이 어려울 수 있습니다. 9시 이후에 다시 걸어 보세요.';
    if(h>=18) return t+'저녁 6시 이후 — 영업시간이 끝났을 수 있습니다. 내일 오전 9시 알림으로 받아 두세요.';
    return t+'전화하기 좋은 시간대입니다 — 질문 3개를 순서대로 물어보세요.';
  };
  var nextCallSlot=function(){
    var d=new Date();
    var c=new Date(d.getFullYear(), d.getMonth(), d.getDate(), 9, 0, 0, 0);
    if(c.getDay()!==0 && d.getHours()<8) return c;
    for(var i=0;i<7;i++){
      c.setDate(c.getDate()+1);
      if(c.getDay()!==0) return c;
    }
    return c;
  };
  var icsEsc=function(s){ return String(s==null?'':s).replace(/\\/g,'\\\\').replace(/\r?\n/g,'\\n').replace(/;/g,'\\;').replace(/,/g,'\\,'); };
  var icsFold=function(line){
    var out=[], cur=String(line), first=true;
    while(cur.length){
      var limit=first?75:74, bytes=0, i=0;
      for(; i<cur.length; i++){
        var cc=cur.charCodeAt(i);
        var b=cc<128?1:(cc<2048?2:3);
        if(bytes+b>limit) break;
        bytes+=b;
      }
      if(i===0) i=1;
      out.push((first?'':' ')+cur.slice(0,i));
      cur=cur.slice(i); first=false;
    }
    return out.join('\r\n');
  };
  var icsStamp=function(d){
    return d.getUTCFullYear()+pad2(d.getUTCMonth()+1)+pad2(d.getUTCDate())+'T'+pad2(d.getUTCHours())+pad2(d.getUTCMinutes())+pad2(d.getUTCSeconds())+'Z';
  };
  var buildIcs=function(o, slot){
    var end=new Date(slot.getTime()+30*60000);
    var desc=['부천 '+o.cat+(o.name?(' · '+o.name):'')+(o.label?(' · AI 주장: '+o.label):''), '전화로 물어볼 것:'];
    (o.qs||[]).forEach(function(x,i){ desc.push((i+1)+') '+x); });
    if(o.url) desc.push('검증 페이지: '+o.url);
    if(o.week) desc.push('자료: GenRank.com '+o.week+' 측정');
    var lines=[
      'BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//ai-verify-bucheon//v4 KO','CALSCALE:GREGORIAN','METHOD:PUBLISH',
      'BEGIN:VEVENT',
      'UID:'+(o.uid||('grb-'+Date.now()))+'@ai-verify-bucheon',
      'DTSTAMP:'+icsStamp(new Date()),
      'DTSTART:'+icsStamp(slot),
      'DTEND:'+icsStamp(end),
      'SUMMARY:'+icsEsc('전화 확인 — '+(o.name||('부천 '+o.cat))),
      'DESCRIPTION:'+icsEsc(desc.join('\n')),
      'BEGIN:VALARM','ACTION:DISPLAY','DESCRIPTION:'+icsEsc('전화로 물어볼 것 3개 — '+(o.name||o.cat)),'TRIGGER:PT0M','END:VALARM',
      'END:VEVENT','END:VCALENDAR'
    ];
    return lines.map(icsFold).join('\r\n')+'\r\n';
  };
  var downloadIcs=function(ics, filename){
    try{
      var blob=new Blob([ics],{type:'text/calendar;charset=utf-8'});
      var url=URL.createObjectURL(blob);
      var a=document.createElement('a');
      a.href=url; a.download=filename; document.body.appendChild(a); a.click();
      setTimeout(function(){ URL.revokeObjectURL(url); if(a.parentNode) a.parentNode.removeChild(a); }, 1500);
      return true;
    }catch(e){ return false; }
  };
  var act=$('[data-act="entity"]');
  if(act && actData && actData.kind==='entity'){
    var slug=actData.slug, key=KSB+slug;
    var qBoxes=$$('[data-qc]', act), radios=$$('input[name="actres"]', act), memo=$('[data-act-memo]', act);
    var verdict=$('[data-act-verdict]', act), saved=$('[data-act-saved]', act), nowEl=$('[data-act-now]', act);
    if(nowEl) nowEl.textContent=nowHint();
    var state=storeGet(key)||{};
    var applyState=function(){
      qBoxes.forEach(function(b,i){ b.checked=!!(state.c&&state.c[i]); });
      radios.forEach(function(r){ r.checked=(state.r===r.value); });
      if(memo) memo.value=state.m||'';
    };
    var verdictFor=function(){
      var ai=actData.status, r=state.r, cls='is-wait', html='';
      if(!r && !(state.c&&state.c.some(Boolean)) && !state.m){
        if(verdict){ verdict.className='act-verdict is-wait'; verdict.innerHTML='<b>아직 기록 없음</b> — 통화 후 결과를 고르면 AI 주장과 나란히 비교해 드립니다.'; }
        if(saved) saved.textContent='';
        return;
      }
      if(!r){ cls='is-wait'; html='<b>질문 체크·메모만 저장됨</b> — 통화 결과(운영 중 / 휴무·변경 등)를 고르면 AI 주장과 비교합니다.'; }
      else if(r==='changed'){
        if(ai==='danger'||ai==='warn'){ cls='is-match'; html='<b>AI 의심과 일치</b> — AI 주장 ‘'+actData.label+'’ · 직접 확인 ‘휴무·종료·변경 확인’'; }
        else { cls='is-mismatch'; html='<b>AI와 다름</b> — AI 주장은 ‘'+actData.label+'’이었지만 직접 확인 결과는 ‘휴무·종료·변경 확인’입니다.'; }
      } else if(r==='open'){
        if(ai==='danger'){ cls='is-mismatch'; html='<b>AI와 다름</b> — AI 답변은 ‘운영 종료’를 언급했지만 직접 확인 결과는 ‘운영 중’입니다.'; }
        else if(ai==='warn'){ cls='is-match'; html='<b>직접 확인: 운영 중</b> — AI 주장 ‘변동 주의’. 지금은 열려 있으니 휴무·예약 조건은 그대로 확인하세요.'; }
        else { cls='is-match'; html='<b>AI 주장과 일치</b> — AI ‘'+actData.label+'’ · 직접 확인 ‘운영 중’'; }
      } else if(r==='booking'){
        cls=(ai==='note')?'is-match':'is-wait';
        html=(ai==='note')?'<b>AI 주장과 일치</b> — AI ‘예약제’ · 직접 확인 ‘예약 필요’':'<b>직접 확인: 예약 필요</b> — AI 주장 ‘'+actData.label+'’. 예약하고 방문하세요.';
      } else if(r==='nocall'){
        cls='is-wait'; html='<b>연결 안 됨</b> — 영업시간 안에 다시 걸어 보세요. ‘캘린더 알림 받기(.ics)’를 받아 두면 편합니다.';
      }
      if(verdict){ verdict.className='act-verdict '+cls; verdict.innerHTML=html; }
      if(saved){
        saved.textContent=state.t?('이 브라우저에 저장됨 · '+new Date(state.t).toLocaleString('ko-KR',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'})):'';
        if(!storeOK) saved.textContent='브라우저 저장이 막혀 있어 이 화면을 닫으면 기록이 사라집니다.';
      }
    };
    var save=function(){
      state.c=qBoxes.map(function(b){ return b.checked?1:0; });
      state.t=Date.now();
      storeSet(key, state);
      verdictFor();
    };
    qBoxes.forEach(function(b){ b.addEventListener('change', save); });
    radios.forEach(function(r){ r.addEventListener('change', function(){ state.r=r.value; save(); }); });
    var memoT=null;
    if(memo) memo.addEventListener('input', function(){ state.m=memo.value; if(memoT) clearTimeout(memoT); memoT=setTimeout(save, 300); });
    applyState(); verdictFor();
    var copyBtn=$('[data-act-copy]', act);
    if(copyBtn) copyBtn.addEventListener('click', function(){
      var txt=(actData.name||('부천 '+actData.cat))+' — 부천 '+actData.cat+' 전화로 물어볼 것\n'
        +(actData.qs||[]).map(function(s,i){ return (i+1)+') '+s; }).join('\n')
        +(actData.week?('\n(AI 추천 검증실 · 부천 · GenRank.com '+actData.week+' 측정)'):'');
      var done=function(ok){ copyBtn.textContent=ok?'복사됨':'복사 실패 — 질문을 길게 눌러 선택하세요'; setTimeout(function(){ copyBtn.textContent='질문 3개 복사'; }, 2200); };
      if(navigator.clipboard && navigator.clipboard.writeText){
        navigator.clipboard.writeText(txt).then(function(){ done(true); }, function(){ done(false); });
      } else { done(false); }
    });
    var icsBtn=$('[data-act-ics]', act);
    if(icsBtn) icsBtn.addEventListener('click', function(ev){
      var ics=buildIcs({uid:'grb-'+slug, name:actData.name, cat:actData.cat, label:actData.label, qs:actData.qs, url:actData.url, week:actData.week}, nextCallSlot());
      var fn=('부천-'+actData.cat+'-'+(actData.name||'')+'-전화확인.ics').replace(/[\\\/:*?"<>|]/g,'').replace(/\s+/g,'-');
      if(downloadIcs(ics, fn)) ev.preventDefault();
    });
  }
  var catAct=$('[data-act="category"]');
  if(catAct && actData && actData.kind==='category'){
    var cnow=$('[data-act-now]', catAct);
    if(cnow) cnow.textContent=nowHint();
    var erows=$$('.ent[id]');
    var labels={open:'운영 중',changed:'휴무·종료·변경',booking:'예약 필요',nocall:'연결 안 됨'};
    var rsMap=actData.rowStatus||{};
    var nChecked=0, nMismatch=0, names=[];
    erows.forEach(function(row){
      var s=storeGet(KSB+row.id);
      if(!s || (!s.r && !(s.c&&s.c.some(Boolean)) && !s.m)) return;
      nChecked++;
      var txt=labels[s.r]||'기록 있음', ai=rsMap[row.id];
      var mis=(s.r==='changed' && ai!=='danger' && ai!=='warn') || (s.r==='open' && ai==='danger');
      if(mis) nMismatch++;
      var h=row.querySelector('.ehead');
      if(h){
        var b=document.createElement('span');
        b.className='mybadge'+(mis?' is-mismatch':'');
        b.textContent='내 확인 · '+txt;
        h.appendChild(b);
      }
      if(names.length<4){
        var hn=row.querySelector('h3');
        names.push((hn?hn.textContent:'')+'('+txt+(mis?', AI와 다름':'')+')');
      }
    });
    var sum=$('[data-cat-summary]', catAct);
    if(sum){
      if(!nChecked) sum.innerHTML='<b>내 직접 확인 기록</b> — 아직 없습니다. 목록에서 업체를 열어 ‘전화로 확인한 결과’를 고르면 여기에 쌓이고, 각 줄에 표시됩니다.';
      else sum.innerHTML='<b>내 직접 확인 기록</b> — 이 목록 '+erows.length+'곳 중 <b>'+nChecked+'곳</b> 확인'+(nMismatch?(' · AI와 다른 기록 <b>'+nMismatch+'곳</b>'):' · AI 주장과 다른 기록 없음')+' · '+names.join(' · ')+(nChecked>4?' 등':'');
    }
    var icsBtn2=$('[data-act-ics]', catAct);
    if(icsBtn2) icsBtn2.addEventListener('click', function(ev){
      var ics=buildIcs({uid:'grb-cat-'+actData.catKey, name:actData.top, cat:actData.cat, label:actData.label, qs:actData.qs, url:actData.url, week:actData.week}, nextCallSlot());
      var fn=('부천-'+actData.cat+'-전화확인.ics').replace(/[\\\/:*?"<>|]/g,'').replace(/\s+/g,'-');
      if(downloadIcs(ics, fn)) ev.preventDefault();
    });
  }
})();
