// Shared scales keep the same color meaning as the timeline moves.
let volumeMax = 0
const nonState = new Set(DATA.config.non_state_recipients)
const getSupplier = d => DATA.shares.find(r=>r.period_start===d.period_start &&
  r.recipient===d.recipient && r.supplier===$('supplier').value)

function metric(d,mode){
  if(d.total_tiv_millions==null)return {text:'No deliveries identified'}
  if(!d.total_tiv_millions)return {zero:true,text:'Reported zero'}
  if(mode==='volume')return {value:d.total_tiv_millions/volumeMax,text:fmt(d.total_tiv_millions)+' million TIV'}
  if(mode==='hhi')return {value:d.supplier_hhi,text:'HHI '+d.supplier_hhi.toFixed(3)}
  if(mode==='supplier'){
    const r=getSupplier(d)
    if(!r)return {text:'No deliveries identified from this supplier'}
    if(!r.tiv_millions)return {zero:true,text:'Reported zero from this supplier'}
    return {value:r.share_pct/100,text:r.supplier+' · '+pct(r.share_pct)}
  }
  return {value:d.leading_share_pct/100,key:d.status==='tie'?'Tie':d.leading_suppliers,
          text:d.leading_suppliers+' · '+pct(d.leading_share_pct)}
}

function drawMap(rows,selected){
  const mode=$('view').value, supplier=$('supplier').value
  const ink=mode==='supplier'?color(supplier):mode==='volume'?'#365e78':'#87443c'
  $('supplierBox').hidden=mode!=='supplier'
  $('heading').textContent=mode==='supplier'?supplier+' · share':$('view').selectedOptions[0].text
  map.setAttribute('aria-label',$('heading').textContent+' by recipient state')
  const keys=new Set()
  for(const d of rows){
    const p=shapes.get(d.recipient)
    if(!p)continue
    if(!inRegion(d.recipient)){
      p.setAttribute('class','land')
      p.setAttribute('fill','#f9f9f6')
      p.replaceChildren()
      continue
    }
    const m=metric(d,mode)
    if(m.key)keys.add(m.key)
    p.setAttribute('class','land active'+(selected===d.recipient?' selected':''))
    p.setAttribute('fill',m.zero?'url(#zero)':m.value==null?'#bfc2c3':m.key?color(m.key):ink)
    p.setAttribute('fill-opacity',m.value==null?1:.16+.58*m.value)
    p.setAttribute('aria-label',d.recipient+' · '+m.text)
  }
  const legend=$('legend')
  legend.replaceChildren()
  for(const k of [...keys].sort()){
    const el=document.createElement('span'),chip=document.createElement('i')
    chip.style.background=color(k);el.append(chip,k);legend.append(el)
  }
  if(mode!=='leader'){
    const scale=document.createElement('div'),swatch=document.createElement('span')
    scale.className='scale'
    swatch.style.background='linear-gradient(to right, color-mix(in srgb,'+ink+' 16%,white),color-mix(in srgb,'+ink+' 74%,white))'
    scale.append('0',swatch,mode==='volume'?fmt(volumeMax)+' million TIV':mode==='hhi'?'1':'100%')
    legend.append(scale)
  }
  $('mapKey').textContent={
    leader:'Deeper color indicates a larger leading share.',
    supplier:'Share of each state’s total. Gray and stripes refer to the selected supplier.',
    volume:'Total per period, using a common scale across all periods.',
    hhi:'Higher scores indicate greater reliance on fewer suppliers.'
  }[mode]
}

function jumpToEvent(year){
  if(timer)$('play').click()
  // Match the chart's end-year labels even if the first recipient changes.
  const start=$('timeline').value==='rolling'
    ? Math.max(c.start_year,year-c.period_years+1)
    : years.filter(y=>y<=year).at(-1)
  if(years.includes(start))render(years.indexOf(start))
}

function context(d){
  const box=$('context')
  if(!box.childElementCount){
    for(const event of DATA.events){
      if(event.year<c.start_year || event.year>c.end_year)continue
      const row=document.createElement('div'),button=document.createElement('button')
      const year=document.createElement('strong'),link=document.createElement('a')
      row.dataset.year=event.year
      year.textContent=event.year
      button.append(year,event.title)
      button.onclick=()=>jumpToEvent(event.year)
      link.href=event.source;link.target='_blank';link.rel='noopener'
      link.textContent='↗';link.title='Source for '+event.title
      link.setAttribute('aria-label',link.title)
      row.append(button,link);box.append(row)
    }
  }
  let first=null,nearest=null
  for(const row of box.children){
    const year=Number(row.dataset.year)
    const active=year>=d.period_start && year<=d.period_end
    row.classList.toggle('current',active)
    if(active && !first)first=row
    if(!nearest && year>=d.period_start)nearest=row
  }
  $('eventPeriod').textContent=label(d)+(first?'':' · No listed event')
  const target=($('timeline').value==='rolling' && box.querySelector('[data-year="'+d.period_end+'"]')) || first || nearest || box.lastElementChild
  if(target)box.scrollTop=target.offsetTop-24
}

function chooseProfiles(preferred){
  const filter=$('actors').value
  const menu=$('country')
  menu.replaceChildren()
  for(const name of names.filter(inRegion)){
    if(filter==='all'||(filter==='group')===nonState.has(name))menu.add(new Option(name,name))
  }
  if([...menu.options].some(o=>o.value===preferred))menu.value=preferred
}
