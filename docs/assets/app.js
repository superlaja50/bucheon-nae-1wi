(function(){
  var bar=document.querySelector('[data-filterbar]');
  if(bar){
    var btns=bar.querySelectorAll('.fbtn');
    var rows=document.querySelectorAll('[data-status]');
    var cnt=document.querySelector('[data-fcount]');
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
  var q=document.getElementById('catsearch');
  if(q){
    var crows=[].slice.call(document.querySelectorAll('#fields .catrow'));
    var ccnt=document.getElementById('catcount');
    var filt=function(){
      var t=(q.value||'').trim().toLowerCase(), n=0;
      crows.forEach(function(r){
        var ok=!t||r.textContent.toLowerCase().indexOf(t)>-1;
        r.classList.toggle('is-hidden',!ok); if(ok) n++;
      });
      document.querySelectorAll('#fields .group').forEach(function(g){
        g.classList.toggle('is-hidden', !g.querySelector('.catrow:not(.is-hidden)'));
      });
      if(ccnt) ccnt.textContent=(t?'검색 결과 ':'전체 ')+n+'개 업종'+(t&&!n?' — 다른 낱말로 찾아보세요':'');
    };
    q.addEventListener('input',filt);
    if((q.value||'').trim()) filt();
  }
})();
