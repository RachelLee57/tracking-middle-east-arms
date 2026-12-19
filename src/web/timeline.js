// Keep the selected end year when changing time resolution.
function setTimeline(anchor){
  const mode=$('timeline').value
  ;({periods,shares}=DATA.timelines[mode])
  years=[...new Set(periods.map(d=>d.period_start))].sort((a,b)=>a-b)
  volumeMax=Math.max(0,...periods.map(d=>d.total_tiv_millions||0))
  $('period').replaceChildren()
  const windows=years.map(y=>periods.find(d=>d.period_start===y))
  for(const d of windows)$('period').add(new Option(label(d),d.period_start))
  index=anchor==null?Math.max(0,years.indexOf(c.default_period)):
    Math.max(0,windows.findIndex(d=>d.period_end>=anchor))
  $('slider').max=years.length-1
  $('resolution').textContent={
    fixed:'Separate periods. The final year may form a partial period.',
    annual:'One calendar year per step.',
    rolling:'Trailing windows advance one year at a time. Chart labels show the ending year. Do not add overlapping windows.'
  }[mode]
}
function regionFor(name){
  return Object.keys(c.regions).find(r=>c.regions[r].includes(name))||'Other'
}
function inRegion(name){
  return !$('region').value || regionFor(name)===$('region').value
}
function changeRegion(){
  const available=names.filter(inRegion)
  const menu=$('actors')
  menu.options[1].disabled=!available.some(n=>!nonState.has(n))
  menu.options[2].disabled=!available.some(n=>nonState.has(n))
  if(menu.selectedOptions[0].disabled)menu.value='all'
  chooseProfiles($('country').value)
  for(const [name,p] of shapes){
    p.style.pointerEvents=inRegion(name)?'auto':'none'
    p.style.opacity=inRegion(name)?1:0.2
  }
  for(const t of map.querySelectorAll('text'))t.style.display=inRegion(t.textContent)?'':'none'
  // Fit the selected region without changing geographic proportions.
  const boxes=[...shapes].filter(([name])=>inRegion(name)).map(([,p])=>p.getBBox())
  let box=[0,0,1200,500]
  if($('region').value && boxes.length){
    const x=Math.min(...boxes.map(b=>b.x)),y=Math.min(...boxes.map(b=>b.y))
    const width=Math.max(...boxes.map(b=>b.x+b.width))-x
    const height=Math.max(...boxes.map(b=>b.y+b.height))-y
    const fitted=Math.max(410,width+90,(height+50)*1.65)
    const high=Math.max(height+50,fitted/2.4)
    box=[x+(width-fitted)/2,y+(height-high)/2,fitted,high]
  }
  map.setAttribute('viewBox',box.join(' '))
  map.style.setProperty('--map-label',Math.max(12,box[2]/52)+'px')
  $('range').textContent=c.start_year+' — '+c.end_year+'  /  '+available.length+' RECIPIENTS'
  render()
}
function setupTimeline(){
  for(const region of [...new Set(names.map(regionFor))].sort())$('region').add(new Option(region,region))
  $('region').onchange=changeRegion
  $('timeline').options[0].textContent=c.period_years+'-year periods'
  $('timeline').options[2].textContent='Rolling '+c.period_years+'-year'
  $('timeline').options[2].disabled=!DATA.timelines.rolling.periods.length
  $('timeline').onchange=()=>{
    const anchor=periods.find(d=>d.period_start===years[index]).period_end
    setTimeline(anchor)
    render()
  }
  setTimeline()
}
