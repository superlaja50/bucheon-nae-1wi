(function(){
  var bar=document.querySelector('[data-filterbar]');
  if(!bar) return;
  var btns=bar.querySelectorAll('.fbtn');
  var rows=document.querySelectorAll('[data-status]');
  var cnt=document.querySelector('[data-fcount]');
  function apply(f){
    var shown=0;
    rows.forEach(function(r){
      var ok=(f==='all'||r.getAttribute('data-status')===f);
      r.classList.toggle('is-hidden', !ok);
      if(ok) shown++;
    });
    btns.forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-filter')===f?'true':'false'); });
    if(cnt) cnt.textContent='표시 중 '+shown+'곳';
  }
  btns.forEach(function(b){ b.addEventListener('click', function(){ apply(b.getAttribute('data-filter')); }); });
  apply('all');
})();
