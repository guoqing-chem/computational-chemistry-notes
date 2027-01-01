(function(){
  var d=document, root=d.documentElement, $=function(s){return d.querySelector(s)};
  function save(k,v){try{localStorage.setItem(k,v)}catch(e){}}
  // math; if KaTeX fails to load, the LaTeX source stays visible
  if(window.katex)d.querySelectorAll('.math').forEach(function(e){
    katex.render(e.textContent,e,{displayMode:e.tagName==='DIV',throwOnError:false,strict:false});
  });
  $('.theme').onclick=function(){
    var dark=root.dataset.theme?root.dataset.theme==='dark':matchMedia('(prefers-color-scheme:dark)').matches;
    root.dataset.theme=dark?'light':'dark';save('theme',root.dataset.theme);
  };
  // keep the same section when switching language
  var lang=$('.lang'), base=lang.getAttribute('href'), cur='';
  lang.onclick=function(){save('lang',lang.dataset.lang);lang.href=base+(cur?'#'+cur:'')};
  var menu=$('.menu'), nav=$('#nav');
  if(nav)menu.onclick=function(){menu.setAttribute('aria-expanded',nav.classList.toggle('open'))};
  else menu.remove();
  var hs=[].slice.call(d.querySelectorAll('main h2[id]')), links={};
  d.querySelectorAll('.toc a').forEach(function(a){links[a.getAttribute('href').slice(1)]=a});
  function spy(){
    var id='';hs.forEach(function(h){if(h.getBoundingClientRect().top<120)id=h.id});
    if(id===cur)return;if(links[cur])links[cur].classList.remove('on');cur=id;if(links[cur])links[cur].classList.add('on');
  }
  if(nav){addEventListener('scroll',spy,{passive:true});spy()}
  d.querySelectorAll('.toc-m a').forEach(function(a){a.addEventListener('click',function(){$('.toc-m').open=false})});
  addEventListener('beforeprint',function(){d.querySelectorAll('.answers').forEach(function(x){x.open=true})});
  // search within the published sections
  var q=$('.search input'), box=$('.hits');
  function add(p,t,c){var e=d.createElement(t);e.textContent=c;p.appendChild(e);return e}
  q.oninput=function(){
    var w=q.value.trim().toLowerCase();box.textContent='';box.hidden=!w;if(!w)return;
    var r=(window.SEARCH||[]).filter(function(x){return (x[1]+' '+x[2]).toLowerCase().indexOf(w)>=0}).slice(0,12);
    if(!r.length)add(box,'p',d.body.dataset.none);
    r.forEach(function(x){
      var a=add(box,'a','');a.href=x[0];add(a,'b',x[1]);
      var i=Math.max(0,x[2].toLowerCase().indexOf(w)), s=Math.max(0,i-24);
      a.appendChild(d.createTextNode((s?'…':'')+x[2].slice(s,i)));add(a,'mark',x[2].slice(i,i+w.length));
      a.appendChild(d.createTextNode(x[2].slice(i+w.length,i+w.length+60)+'…'));
      a.onclick=function(){box.hidden=true};
    });
  };
  d.addEventListener('click',function(e){if(!e.target.closest('.search'))box.hidden=true});
  d.addEventListener('keydown',function(e){if(e.key==='Escape'){box.hidden=true;if(nav)nav.classList.remove('open')}});
})();
