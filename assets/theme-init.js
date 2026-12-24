(function(){
  var m="system";
  try{var s=localStorage.getItem("tr:theme");if(s==="light"||s==="dark"||s==="system")m=s;}catch(e){}
  var d=m==="dark"||(m==="system"&&window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches);
  var r=document.documentElement;
  r.setAttribute("data-theme",d?"dark":"light");
  r.setAttribute("data-theme-mode",m);
  /* Christmas theme: on by default 24-26 December (local date, every year); visitor choice per year in localStorage "tr:xmas:<year>". */
  var now=new Date(),season=now.getMonth()===11&&now.getDate()>=24&&now.getDate()<=26,xp=null;
  try{xp=localStorage.getItem("tr:xmas:"+now.getFullYear());}catch(e){}
  if(season)r.setAttribute("data-xmas-season","1");
  r.setAttribute("data-christmas",season&&xp!=="off"?"on":"off");
})();
