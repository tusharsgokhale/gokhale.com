// Site-wide reading language: "mixed" (Marathi and English side by side, as the site was first made),
// "en" or "mr". Load it in <head>, before the page draws, so text never flashes in the wrong language.
//
// In HTML, mark text with the languages it is shown in:
//   <span data-sl="mixed mr" lang="mr">लेख</span><span data-sl="mixed"> · </span><span data-sl="mixed en">Articles</span>
//   <p data-sl="mixed en">English text</p><p data-sl="mr" lang="mr">मराठी मजकूर</p>
// Anything without data-sl shows in every language.
// Attributes (placeholder, title, aria-label, alt): list them in data-sl-attr and give each language's
// value as data-sl-en-<attr> and data-sl-mr-<attr>; the attribute as written is the mixed value.
// "text" in data-sl-attr does the same for the element's text (an <option> keeps its value attribute).
//   <input placeholder="नाव शोधा · Search" data-sl-attr="placeholder" data-sl-en-placeholder="Search" data-sl-mr-placeholder="नाव शोधा">
//
// In scripts: SL.lang, SL.set(l), SL.on(fn), SL.t(mr, en), SL.n(number),
// and per-item overrides (one article or one family history): SL.local(key), SL.setLocal(key, l).
// A per-item choice lasts until the reader changes the site-wide switch, which clears them all.
(function(){
  var MODES=['mixed','en','mr'],KEY='siteLang',LOC='siteLang:';
  function get(k){try{return localStorage.getItem(k)}catch(e){return null}}
  function put(k,v){try{v==null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch(e){}}
  var lang=get(KEY);
  if(MODES.indexOf(lang)<0){
    // Before the site-wide switch, articles and family histories remembered "artLang": carry it over once.
    lang=get('artLang');if(MODES.indexOf(lang)<0)lang='mixed';
    put(KEY,lang);put('artLang',null);
  }
  var root=document.documentElement,pageLang=root.getAttribute('lang')||'mr',subs=[];
  function apply(){root.setAttribute('data-lang',lang);root.setAttribute('lang',lang==='mixed'?pageLang:lang)}
  apply();

  var css='html[data-lang=mixed] [data-sl]:not([data-sl~=mixed]),html[data-lang=en] [data-sl]:not([data-sl~=en]),html[data-lang=mr] [data-sl]:not([data-sl~=mr]){display:none!important}'+
    // The switch in the top bar. It sits on the site-blue band of every page.
    '.sls{display:inline-flex;vertical-align:middle;border:1px solid rgba(255,255,255,.55);border-radius:999px;overflow:hidden;font:600 14px/1 Mukta,"Tiro Devanagari Marathi",system-ui,sans-serif;margin:0 0 0 18px;white-space:nowrap}'+
    '.sls button{font:inherit;color:#e8f2fc;background:transparent;border:0;padding:7px 11px;min-height:34px;cursor:pointer}'+
    '.sls button+button{border-left:1px solid rgba(255,255,255,.35)}.sls button:hover{background:rgba(255,255,255,.14)}'+
    '.sls button[aria-pressed=true]{background:#fff;color:#0f4c81}.sls button:focus-visible{outline:3px solid #f5c451;outline-offset:-3px}'+
    '.sls .w{display:none}@media (min-width:1100px){.sls .w{display:inline}.sls .s{display:none}}'+
    '@media (max-width:640px){.sls{margin:4px 0 0}.sls button{padding:7px 10px}}';
  var st=document.createElement('style');st.textContent=css;(document.head||root).appendChild(st);

  var MRD='०१२३४५६७८९';
  var SL={
    get lang(){return lang},
    modes:MODES,
    // Text for the current language. Mixed shows both, Marathi first.
    t:function(mr,en,l){l=l||lang;return l==='en'?en:l==='mr'?mr:(mr===en?mr:mr+' · '+en)},
    // Numbers in Marathi digits in Marathi mode.
    n:function(x,l){l=l||lang;var s=String(x);return l==='mr'?s.replace(/\d/g,function(d){return MRD[d]}):s},
    set:function(l){
      if(MODES.indexOf(l)<0)return;
      // A new site-wide choice replaces every per-article and per-family choice.
      try{for(var i=localStorage.length-1;i>=0;i--){var k=localStorage.key(i);if(k&&k.indexOf(LOC)===0)localStorage.removeItem(k)}}catch(e){}
      var was=lang;lang=l;put(KEY,l);apply();paint();
      if(was!==l){var alt=altFor(l);if(alt&&alt!==location.pathname){location.href=alt;return}
        subs.forEach(function(f){try{f(l,was)}catch(e){console.error(e)}})}
    },
    on:function(f){subs.push(f)},
    local:function(k){var v=get(LOC+k);return MODES.indexOf(v)<0?null:v},
    setLocal:function(k,l){put(LOC+k,l===lang||MODES.indexOf(l)<0?null:l)}
  };
  window.SL=SL;

  // Plain article pages have an English and a Marathi address (hreflang links): the switch goes to the matching one.
  function altFor(l){
    var h=l==='mixed'?'x-default':l,a=document.querySelector('link[rel=alternate][hreflang="'+h+'"]');
    if(!a)return null;try{return new URL(a.href).pathname}catch(e){return null}
  }

  var LABELS=[['mixed','मिश्र','<span class="w"> · Mixed</span>','Marathi and English together · मराठी व इंग्रजी एकत्र'],
              ['en','<span class="s">EN</span>','<span class="w">English</span>','English'],['mr','मराठी','','Marathi · मराठी']];
  function attrs(){
    var els=document.querySelectorAll('[data-sl-attr]');
    for(var i=0;i<els.length;i++){var el=els[i],names=el.getAttribute('data-sl-attr').split(/\s+/);
      for(var j=0;j<names.length;j++){var a=names[j];if(!a)continue;var k='data-sl-mixed-'+a;
        // "text" stands for the element's own text, for <option>s, which cannot hold marked-up spans.
        var cur=a==='text'?el.textContent:el.getAttribute(a);
        if(!el.hasAttribute(k))el.setAttribute(k,cur||'');
        var v=el.getAttribute('data-sl-'+lang+'-'+a);if(v==null)v=el.getAttribute(k);
        if(a==='text')el.textContent=v;else el.setAttribute(a,v)}}
  }
  SL.attrs=attrs;
  function paint(){
    attrs();
    var bs=document.querySelectorAll('.sls button');
    for(var i=0;i<bs.length;i++)bs[i].setAttribute('aria-pressed',bs[i].getAttribute('data-set')===lang?'true':'false');
  }
  function mount(){
    var slots=document.querySelectorAll('[data-sl-slot]');
    for(var i=0;i<slots.length;i++){
      var s=slots[i];if(s.querySelector('.sls'))continue;
      var g=document.createElement('span');g.className='sls';g.setAttribute('role','group');g.setAttribute('aria-label','Language · भाषा');
      g.innerHTML=LABELS.map(function(x){return '<button type="button" data-set="'+x[0]+'" title="'+x[3]+'"'+(x[0]==='mr'?' lang="mr"':x[0]==='en'?' lang="en"':'')+'>'+x[1]+x[2]+'</button>'}).join('');
      g.addEventListener('click',function(e){var b=e.target.closest('button');if(b)SL.set(b.getAttribute('data-set'))});
      s.appendChild(g);
    }
    paint();
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount);else mount();
  // Another tab changed the language: follow it.
  addEventListener('storage',function(e){if(e.key===KEY&&MODES.indexOf(e.newValue)>=0&&e.newValue!==lang){var was=lang;lang=e.newValue;apply();paint();subs.forEach(function(f){try{f(lang,was)}catch(_){}})}});
})();
