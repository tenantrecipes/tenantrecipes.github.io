(function(){
  var m="system";
  try{var s=localStorage.getItem("tr:theme");if(s==="light"||s==="dark"||s==="system")m=s;}catch(e){}
  var d=m==="dark"||(m==="system"&&window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches);
  var r=document.documentElement;
  r.setAttribute("data-theme",d?"dark":"light");
  r.setAttribute("data-theme-mode",m);
})();
