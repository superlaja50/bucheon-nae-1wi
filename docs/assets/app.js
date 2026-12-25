(function(){
  var KEY='bucheon-1wi-profile';
  var DATA=window.__DATA__;
  if(!DATA) return;
  function getProfile(){ try{ var p=localStorage.getItem(KEY); return (p&&DATA.profiles.some(function(x){return x[0]===p}))?p:'adult_m'; }catch(e){ return 'adult_m'; } }
  function setProfile(p){ try{ localStorage.setItem(KEY,p); }catch(e){} }
  function judge(ent,catKey,profile){
    var f=ent.flags||{};
    if(profile==='adult_m'&&f.women_only) return {code:'no',label:'해당 없음',reason:'여성 전용'};
    if(profile==='adult_f'&&f.men_only) return {code:'no',label:'해당 없음',reason:'남성 전용'};
    if((profile==='adult_m'||profile==='adult_f')&&catKey==='services-health-pediatrics') return {code:'no',label:'해당 없음',reason:'어린이 소아과 진료'};
    if(f.closure) return {code:'warn',label:'확인 필요',reason:'AI가 휴무·종료를 말함'};
    return {code:'ok',label:'후보',reason:''};
  }
  function apply(profile){
    document.documentElement.setAttribute('data-profile',profile);
    // 프로필 칩
    document.querySelectorAll('[data-profile-chip]').forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-profile-chip')===profile?'true':'false'); });
    // 홈: 업종별 나의 1위
    document.querySelectorAll('[data-catrow]').forEach(function(row){
      var key=row.getAttribute('data-catrow');
      var cat=DATA.byKey[key]; if(!cat) return;
      var top=null, skipped=[];
      for(var i=0;i<cat.entities.length;i++){ var e=cat.entities[i]; var v=judge(e,key,profile); if(v.code!=='no'){ top=e; break;} else skipped.push(e); }
      var out=row.querySelector('.top1');
      if(!out) return;
      if(!top){ out.innerHTML='<span class="note">갈 수 있는 곳이 없습니다.</span>'; return; }
      var html='<span class="rankpos">AI 집계 '+(top.order)+'위</span><span class="nm">'+top.name+'</span>';
      if(skipped.length){ html+='<span class="note">앞의 '+skipped.length+'곳은 해당 없음 ('+skipped.map(function(x){return x.name;}).join(', ')+')</span>'; }
      else { html+='<span class="note">'+top.mentions+'/24번 호명 · AI '+(top.models_named)+'곳이 말함</span>'; }
      out.innerHTML=html;
    });
    // 카테고리 페이지: 나의 1위 블록 + 각 업체 판정
    var mybox=document.querySelector('[data-myfirst]');
    if(mybox){
      var mkey=mybox.getAttribute('data-myfirst');
      var cat=DATA.byKey[mkey];
      var top=null, skipped=[];
      for(var i=0;i<cat.entities.length;i++){ var e=cat.entities[i]; var v=judge(e,mkey,profile); if(v.code!=='no'){ top=e; break;} else skipped.push({e:e,v:v}); }
      var nm=mybox.querySelector('.nm'), why=mybox.querySelector('.why'), st=mybox.querySelector('.stamp');
      if(top){
        nm.innerHTML='<a href="../../e/'+top.slug+'/index.html" style="text-decoration:none">'+top.name+'</a>';
        var w='<b>4주(' + cat.window.from.slice(5) + '~' + cat.window.to.slice(5) + ') 동안 AI 6곳이 '+top.mentions+'번 호명</b> · '+top.models_named+'곳이 말함';
        var skTop=cat.entities.slice(0,8).map(function(x){return {e:x,v:judge(x,mkey,profile)};}).filter(function(x){return x.v.code==='no';});
        if(skTop.length){ w+='<br>집계 상위 8곳 중 '+skTop.length+'곳은 해당 없음 — ' + skTop.map(function(x){return x.e.order+'위 '+x.e.name+'('+x.v.reason+')';}).join(', '); }
        else if(skipped.length){ w+='<br>해당 없음: ' + skipped.map(function(x){return 'AI 집계 '+x.e.order+'위 '+x.e.name+' — '+x.v.reason;}).join(' / '); }
        why.innerHTML=w;
        var v=judge(top,mkey,profile);
        st.className='stamp'+(v.code==='ok'?' ok':''); st.textContent=(v.code==='ok'?'후보':v.label);
      } else { nm.textContent='갈 수 있는 곳이 없습니다'; why.textContent=''; }
    }
    document.querySelectorAll('[data-verdict-ent]').forEach(function(el){
      var key=el.getAttribute('data-verdict-cat'); var slug=el.getAttribute('data-verdict-ent');
      var cat=DATA.byKey[key]; var ent=cat.entities.filter(function(x){return x.slug===slug;})[0]; if(!ent) return;
      var v=judge(ent,key,profile);
      el.className='verdict v-'+v.code; el.textContent=v.label+(v.reason?' · '+v.reason:'');
      var row=el.closest('.ent'); if(row){ row.classList.toggle('excl', v.code==='no'); }
    });
    document.querySelectorAll('[data-pm-verdict]').forEach(function(el){
      var key=el.getAttribute('data-pm-cat'), slug=el.getAttribute('data-pm-ent');
      var cat=DATA.byKey[key]; var ent=cat.entities.filter(function(x){return x.slug===slug;})[0]; if(!ent) return;
      var v=judge(ent,key,profile); el.className='verdict v-'+v.code; el.textContent=v.label+(v.reason?' · '+v.reason:'');
    });
  }
  document.querySelectorAll('[data-profile-chip]').forEach(function(b){
    b.addEventListener('click',function(){ var p=b.getAttribute('data-profile-chip'); setProfile(p); apply(p); });
  });
  apply(getProfile());
})();
