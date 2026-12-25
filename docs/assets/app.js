(function(){
  var $=function(s,c){return (c||document).querySelector(s)};
  var $$=function(s,c){return [].slice.call((c||document).querySelectorAll(s))};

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

  /* ── 2. 첫 화면 업종·업체 찾기 (히어로 최상단) ── */
  var q=$('#catsearch');
  if(q){
    var crows=$$('#fields .catrow');
    var ccnt=$('#catcount');
    var st=$('#qfstatus');
    var res=$('#qfresults');
    var more=$('#qfmore');
    var clear=$('#qfclear');
    var catsDom=crows.map(function(r){
      var a=r.querySelector('.cname');
      return {n:a?a.textContent:'', u:a?a.getAttribute('href'):''};
    });
    var index=null, indexState='idle';
    var SLOW_MS=1500, TIMEOUT_MS=5000;
    var norm=function(s){ return (s||'').toLowerCase().replace(/\s+/g,''); };
    var setStatus=function(txt,cls){ if(!st) return; st.textContent=txt||''; st.className='qf-status'+(cls?' '+cls:''); };
    var loadIndex=function(){
      if(indexState==='loading'||indexState==='slow'||indexState==='ready') return;
      indexState='loading';
      setStatus('업체 검색 색인을 불러오는 중… 잠시만 기다려 주세요.');
      var slowT=setTimeout(function(){
        if(indexState==='loading'){ indexState='slow'; setStatus('색인 응답이 느립니다 — 계속 기다리는 중입니다. 업종 이름은 아래 60개 업종 목록에서 지금 바로 걸러집니다.','is-slow'); }
      }, SLOW_MS);
      var ctrl=(typeof AbortController!=='undefined')?new AbortController():null;
      var to=setTimeout(function(){ if(ctrl) ctrl.abort(); }, TIMEOUT_MS);
      fetch(q.getAttribute('data-index')||'assets/search-index.json', ctrl?{signal:ctrl.signal}:undefined)
        .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
        .then(function(j){
          clearTimeout(slowT); clearTimeout(to);
          index=j; indexState='ready';
          setStatus('업체 '+(j.n||0).toLocaleString()+'곳 검색 준비됨 — 이름을 넣으면 업종·업체가 바로 나옵니다.');
          if((q.value||'').trim()) run();
        })
        .catch(function(e){
          clearTimeout(slowT); clearTimeout(to);
          indexState='error';
          var why=(e&&e.name==='AbortError')?'응답 시간 초과':((e&&e.message)||'네트워크 오류');
          setStatus('업체 색인을 불러오지 못했습니다('+why+') — 업종 이름은 아래 60개 업종 목록에서 걸러지고, 브라우저 찾기(Ctrl+F)도 그대로 됩니다.','is-warn');
        });
    };
    var li=function(href,title,meta){
      var el=document.createElement('li');
      var a=document.createElement('a'); a.setAttribute('href',href);
      var b=document.createElement('b'); b.textContent=title;
      var m=document.createElement('span'); m.className='rmeta'; m.textContent=meta;
      a.appendChild(b); a.appendChild(m); el.appendChild(a); return el;
    };
    var STATUS_KO={danger:'종료 의심',warn:'변동 주의',note:'예약제',ok:'안심'};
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
      if(!t){ res.hidden=true; return; }
      res.hidden=false;
      var shown=0;
      catsDom.forEach(function(c){ if(shown<6 && norm(c.n).indexOf(t)>-1){ res.appendChild(li(c.u,c.n,'업종')); shown++; } });
      var eShown=0;
      if(index && index.entities){
        for(var i=0;i<index.entities.length && eShown<12;i++){
          var e=index.entities[i];
          if(norm(e[0]).indexOf(t)>-1){ res.appendChild(li(e[2], e[0], e[1]+' · '+(STATUS_KO[e[3]]||''))); eShown++; }
        }
      }
      if(more && n) more.innerHTML='<a href="#fields">아래 60개 업종 목록에서 '+n+'개 업종 보기 ↓</a>';
      if(!shown && !eShown){
        if(indexState==='ready') setStatus('‘'+raw+'’에 해당하는 업종·업체가 없습니다. 다른 낱말로 찾아보세요 (예: 캠핑장, 소아과, 꽃집).','is-warn');
        else if(indexState==='error') setStatus('‘'+raw+'’에 해당하는 업종이 목록에 없습니다. 업체 검색 색인을 불러오지 못해 업체 이름은 찾지 못했습니다.','is-warn');
        else setStatus('‘'+raw+'’에 해당하는 업종이 목록에 없습니다. 업체 색인을 기다리는 중…','is-slow');
      } else if(indexState==='ready'){
        setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 · 업체 '+eShown+'곳');
      } else if(indexState==='error'){
        setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 (업체 색인은 불러오지 못했습니다)','is-warn');
      } else {
        setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 · 업체 색인을 불러오는 중…', indexState==='slow'?'is-slow':'');
      }
    };
    q.addEventListener('input', function(){ loadIndex(); run(); });
    q.addEventListener('focus', function(){ loadIndex(); });
    if(clear) clear.addEventListener('click', function(){ q.value=''; run(); q.focus(); });
    if((q.value||'').trim()) run();
    loadIndex();
  }

  /* ── 3. 자료 상태(fetch_status.json) — 로딩·느린 응답·실패 안내 ── */
  var ds=$$('[data-fetchstatus]');
  if(ds.length && typeof fetch==='function'){
    var week=ds[0].getAttribute('data-week')||'';
    var url=ds[0].getAttribute('data-status-url')||'data/fetch_status.json';
    var base='마지막으로 받은 판('+week+') 기준 화면을 그대로 보여 줍니다.';
    var fmt=function(s){ if(!s) return '기록 없음'; return String(s).replace('T',' ').replace(/\+\d\d:\d\d$|Z$/,'')+' UTC'; };
    var render=function(txt,cls){ ds.forEach(function(el){ el.textContent=txt; el.className='datastatus'+(cls?' '+cls:''); }); };
    var sT=setTimeout(function(){ render('자료 상태 응답이 느립니다 — 확인 중입니다. '+base,'is-slow'); }, 4000);
    var ctrl2=(typeof AbortController!=='undefined')?new AbortController():null;
    var rT=setTimeout(function(){ if(ctrl2) ctrl2.abort(); }, 8000);
    fetch(url, ctrl2?{signal:ctrl2.signal}:undefined)
      .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
      .then(function(j){
        clearTimeout(sT); clearTimeout(rT);
        if(j && j.ok===false){
          render('⚠ GenRank.com API에서 새 자료를 받지 못해 '+base+' (오류: '+(j.error||'응답 없음')+')','is-warn');
        } else {
          render('자료 상태 정상 · '+(j.week_start||week)+' 판 · 마지막 갱신 '+fmt(j.last_success)+' (data/fetch_status.json)');
        }
      })
      .catch(function(e){
        clearTimeout(sT); clearTimeout(rT);
        var why=(e&&e.name==='AbortError')?'응답 시간 초과(8초)':((e&&e.message)||'네트워크 오류');
        render('자료 상태 파일(data/fetch_status.json)을 불러오지 못했습니다('+why+'). '+base,'is-warn');
      });
  }
})();
