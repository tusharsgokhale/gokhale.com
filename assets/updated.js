// Fills the footer's "Last updated" line from the page's Last-Modified header,
// which GitHub Pages sets on every deploy, so the date never needs editing by hand.
(function(){
  var el=document.getElementById('upd'); if(!el) return;
  var t=new Date(document.lastModified);
  // With no Last-Modified header the browser reports "now": hide the line rather than show a false date.
  if(isNaN(t)||Math.abs(Date.now()-t)<5000) return;
  var p={}; new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',day:'numeric',month:'numeric',year:'numeric'})
    .formatToParts(t).forEach(function(x){p[x.type]=+x.value});
  var MR=['जानेवारी','फेब्रुवारी','मार्च','एप्रिल','मे','जून','जुलै','ऑगस्ट','सप्टेंबर','ऑक्टोबर','नोव्हेंबर','डिसेंबर'];
  var EN=['January','February','March','April','May','June','July','August','September','October','November','December'];
  var mrn=function(n){return String(n).replace(/\d/g,function(d){return '०१२३४५६७८९'[d]})};
  var tm=el.querySelector('time');
  tm.dateTime=p.year+'-'+String(p.month).padStart(2,'0')+'-'+String(p.day).padStart(2,'0');
  // Both dates are written; assets/lang.js shows the one (or both) the reader chose.
  tm.innerHTML='<span data-sl="mixed mr" lang="mr">'+mrn(p.day)+' '+MR[p.month-1]+' '+mrn(p.year)+'</span><span data-sl="mixed"> · </span><span data-sl="mixed en" lang="en">'+p.day+' '+EN[p.month-1]+' '+p.year+'</span>';
  el.hidden=false;
})();
