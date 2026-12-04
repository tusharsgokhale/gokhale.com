// Pre-selects the phone country code on the forms from the viewer's own time zone (or, failing that,
// the region in their browser language). Nothing is looked up online; the viewer can still change it.
(function(){
  var TZ={'Asia/Kolkata':'+91','Asia/Calcutta':'+91','Europe/London':'+44','Pacific/Auckland':'+64','Asia/Singapore':'+65',
    'Asia/Dubai':'+971','Asia/Qatar':'+974','Asia/Riyadh':'+966','Asia/Muscat':'+968','Asia/Bahrain':'+973','Asia/Kuwait':'+965',
    'Europe/Berlin':'+49','Europe/Amsterdam':'+31','Europe/Paris':'+33','Europe/Zurich':'+41','Europe/Stockholm':'+46','Europe/Dublin':'+353',
    'Africa/Johannesburg':'+27','Africa/Nairobi':'+254','Asia/Kuala_Lumpur':'+60','Asia/Tokyo':'+81','Asia/Hong_Kong':'+852',
    'Asia/Kathmandu':'+977','Asia/Katmandu':'+977','Pacific/Honolulu':'+1'};
  var US=/^America\/(New_York|Chicago|Denver|Los_Angeles|Phoenix|Anchorage|Juneau|Boise|Detroit|Indiana\/.*|Kentucky\/.*|North_Dakota\/.*|Menominee|Adak|Toronto|Vancouver|Edmonton|Winnipeg|Halifax|Regina|St_Johns|Moncton|Glace_Bay|Whitehorse|Yellowknife|Iqaluit)$/;
  var CC={US:'+1',CA:'+1',IN:'+91',GB:'+44',AU:'+61',NZ:'+64',SG:'+65',AE:'+971',QA:'+974',SA:'+966',OM:'+968',BH:'+973',KW:'+965',
    DE:'+49',NL:'+31',FR:'+33',CH:'+41',SE:'+46',IE:'+353',ZA:'+27',KE:'+254',MY:'+60',JP:'+81',HK:'+852',NP:'+977'};
  function guess(){
    var tz='';try{tz=Intl.DateTimeFormat().resolvedOptions().timeZone||''}catch(e){}
    if(TZ[tz])return TZ[tz];if(US.test(tz))return '+1';if(/^Australia\//.test(tz))return '+61';
    var ls=navigator.languages||[navigator.language||''];
    for(var i=0;i<ls.length;i++){var m=/[-_]([A-Za-z]{2})\b/.exec(ls[i]||'');if(m&&CC[m[1].toUpperCase()])return CC[m[1].toUpperCase()]}
    return null;
  }
  function set(){
    var v=guess();if(!v)return;
    document.querySelectorAll('select[name=cc]').forEach(function(s){
      if(s.dataset.touched)return;
      for(var i=0;i<s.options.length;i++)if(s.options[i].value===v){s.selectedIndex=i;break}
      s.addEventListener('change',function(){s.dataset.touched=1},{once:true});
    });
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',set);else set();
})();
