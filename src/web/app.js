const $ = id => document.getElementById(id)
const {config:c, countries, periods, shares} = DATA
const [w,s,e,n] = c.bounds
const X = x => (x-w)*800/(e-w), Y = y => (n-y)*572/(n-s)
const names = [...new Set(periods.map(d=>d.recipient))]
const years = [...new Set(periods.map(d=>d.period_start))].sort((a,b)=>a-b)
const label = d => d.period_start+(d.period_end===d.period_start?'':'–'+d.period_end)+(d.partial_period?' · partial':'')
const color = name => c.colors[name] || 'hsl('+([...name].reduce((a,b)=>a*31+b.charCodeAt(0)|0,0)>>>0)%360+' 24% 48%)'
const pct = v => v==null?'—':v.toFixed(1)+'%'
const fmt = v => v==null?'—':v.toLocaleString('en-US')
const map = $('map')
const shapes = new Map()
function svg(tag,attrs){
  const node=document.createElementNS(map.namespaceURI,tag)
  for(const [k,v] of Object.entries(attrs)) node.setAttribute(k,v)
  map.append(node)
  return node
}
function setupMap(){
  map.innerHTML='<defs><pattern id="zero" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 6L6 0" stroke="#91abbb" stroke-width="2"/></pattern></defs>'
  for(let x=Math.ceil(w/5)*5;x<e;x+=5) svg('path',{d:'M'+X(x)+' 0v572',stroke:'#d9d9d5'})
  for(let y=Math.ceil(s/5)*5;y<n;y+=5) svg('path',{d:'M0 '+Y(y)+'h800',stroke:'#d9d9d5'})
  const labels=[]
  for(const f of countries){
    const name=names.find(v=>c.aliases[v]===f.id || v===f.name)
    const path=svg('path',{d:f.rings.map(r=>'M'+r.map(([x,y])=>X(x).toFixed(2)+','+Y(y).toFixed(2)).join('L')+'Z').join(''),class:'land',fill:'#f9f9f6','fill-rule':'evenodd'})
    if(!name)continue
    shapes.set(name,path)
    path.onclick=()=>{$('country').value=name;render()}
    if(c.labels[f.id])labels.push([name,...c.labels[f.id]])
  }
  for(const [name,x,y] of labels){
    const t=svg('text',{x:X(x),y:Y(y)})
    t.textContent=name
    t.style.pointerEvents='auto';t.style.cursor='pointer';t.onclick=shapes.get(name).onclick
  }
}
function drawMap(rows,selected){
  const keys=new Set()
  for(const d of rows){
    const p=shapes.get(d.recipient)
    if(!p)continue
    const leader=d.status==='leader'
    const key=d.status==='tie'?'Tie':d.leading_suppliers
    if(key)keys.add(key)
    p.setAttribute('class','land active'+(selected===d.recipient?' selected':''))
    p.setAttribute('fill',key?color(key):d.status==='zero'?'url(#zero)':'#bfc2c3')
    p.setAttribute('fill-opacity',key ? .16+.58*d.leading_share_pct/100:1)
    const title=document.createElementNS(map.namespaceURI,'title')
    title.textContent=d.recipient+' · '+(leader?key+' '+pct(d.leading_share_pct):d.status)
    p.replaceChildren(title)
  }
  $('legend').replaceChildren()
  for(const k of [...keys].sort()){
    const el=document.createElement('span'), chip=document.createElement('i')
    chip.style.background=color(k);el.append(chip,k);$('legend').append(el)
  }
}
function profile(d,history){
  $('scope').textContent=label(d)+(shapes.has(d.recipient)?'':' · Profile only')
  $('volume').textContent=fmt(d.total_tiv_millions)
  $('share').textContent=pct(d.leading_share_pct)
  const bars=$('bars')
  bars.textContent=({missing:'No deliveries identified.',zero:'Only rounded zeros were reported. Shares are undefined.',tie:'Tied leaders'})[d.status]||''
  const list=shares.filter(v=>v.recipient===d.recipient && v.period_start===d.period_start)
  for(const r of list.sort((a,b)=>b.tiv_millions-a.tiv_millions)){
    const row=document.createElement('div'),value=document.createElement('span')
    row.className='row';value.textContent=fmt(r.tiv_millions)+' · '+pct(r.share_pct)
    row.append(r.supplier,value)
    const track=document.createElement('div'),fill=document.createElement('div')
    track.className='track';fill.style.background=color(r.supplier);fill.style.width=(r.share_pct||0)+'%'
    track.append(fill);bars.append(row,track)
  }
  bars.scrollTop=0
  Plotly.react('chart',[{type:'bar',x:years.map(String),y:history.map(r=>r.total_tiv_millions),
    customdata:history.map(label),hovertemplate:'%{customdata}<br>%{y:,} million TIV<extra></extra>',
    marker:{color:years.map(y=>y===d.period_start?'#851f2b':'#526474')}}],
    {paper_bgcolor:'transparent',plot_bgcolor:'transparent',margin:{l:43,r:4,t:10,b:30},
    font:{family:'Public Sans',color:'#000000',size:11},xaxis:{type:'category',dtick:Math.ceil(years.length/5),fixedrange:true},
    yaxis:{gridcolor:'#dedede',fixedrange:true,rangemode:'tozero'}},{responsive:true,displayModeBar:false})
}
let index=Math.max(0,years.indexOf(c.default_period)),timer
function render(i=index){
  index=(i+years.length)%years.length
  const rows=periods.filter(d=>d.period_start===years[index])
  const name=$('country').value
  $('slider').value=index;$('period').selectedIndex=index
  $('date').textContent=label(rows[0])
  drawMap(rows,name)
  profile(rows.find(d=>d.recipient===name),periods.filter(d=>d.recipient===name).sort((a,b)=>a.period_start-b.period_start))
}
function init(){
  if(!names.length){document.querySelector('main').textContent='No exports found. Add CSVs to data/raw and rebuild.';document.querySelector('.time').remove();return}
  $('range').textContent=c.start_year+' — '+c.end_year+'  /  '+names.length+' RECIPIENTS'
  for(const name of names)$('country').add(new Option(name,name))
  for(const year of years)$('period').add(new Option(label(periods.find(d=>d.period_start===year)),year))
  setupMap()
  const ranked=periods.filter(d=>d.period_start===years[index] && shapes.has(d.recipient)).sort((a,b)=>b.total_tiv_millions-a.total_tiv_millions)
  $('country').value=ranked[0]?.recipient||names[0]
  $('slider').max=years.length-1
  $('slider').oninput=()=>render(+$('slider').value)
  $('period').onchange=()=>render($('period').selectedIndex)
  $('country').onchange=()=>render()
  $('prev').onclick=()=>render(index-1)
  $('next').onclick=()=>render(index+1)
  $('play').onclick=()=>{
    if(timer){clearInterval(timer);timer=null}
    else timer=setInterval(()=>render(index+1),1800)
    $('play').textContent=timer?'Ⅱ Pause':'▶ Play'
  }
  render()
  $('chart').on('plotly_click',event=>render(event.points[0].pointNumber))
}
init()
