let map, routeLayer, markerLayer;
function initMap() {
  map = L.map('map', {
    zoomControl: true
  }).setView([39.5, -98.35], 4);

  L.tileLayer(
    'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
    {
      attribution:
        '&copy; OpenStreetMap contributors &copy; CARTO',
      subdomains: 'abcd',
      maxZoom: 20
    }
  ).addTo(map);

  markerLayer = L.layerGroup().addTo(map);
}
function money(value){return value===null||value===undefined?'Not available':'$'+Number(value).toFixed(2)}
function showError(message){const box=document.getElementById('errorBox');box.textContent=message;box.classList.remove('hidden')}
function clearError(){document.getElementById('errorBox').classList.add('hidden')}
function addPin(lat,lon,label,color){
  const icon=L.divIcon({className:'custom-pin',html:`<div style="width:15px;height:15px;border-radius:50%;background:${color};border:3px solid #fff;box-shadow:0 2px 9px #0008"></div>`,iconSize:[15,15],iconAnchor:[7,7]});
  L.marker([lat,lon],{icon}).bindPopup(label).addTo(markerLayer);
}
function renderStops(stops){
  const list=document.getElementById('stopList');list.innerHTML='';
  document.getElementById('stopCount').textContent=stops.length;
  if(!stops.length){list.className='stop-list empty-state';list.textContent='No recommended fuel stops were returned. This may mean the trip is within range or station coordinates are not available.';return}
  list.className='stop-list';
  stops.forEach((s,i)=>{
    const el=document.createElement('div');el.className='stop-item';
    const info=document.createElement('div');info.className='stop-info';
    const name=document.createElement('b');name.textContent=s.name;
    const sub=document.createElement('small');sub.textContent=`${s.city}, ${s.state} • ${s.next_leg_miles} mi to next stop`;
    info.append(name,sub);
    const price=document.createElement('div');price.className='stop-price';
    const amount=document.createElement('b');amount.textContent='$'+Number(s.price_per_gallon).toFixed(3);
    const gallons=document.createElement('small');gallons.textContent=`${s.recommended_gallons} gal`;
    price.append(amount,gallons);
    const number=document.createElement('div');number.className='stop-number';number.textContent=String(i+1);
    el.append(number,info,price);list.append(el);
  });
}
function renderResult(data){
  const r=data.route,f=data.fuel||{},stops=f.stops||[];
  document.getElementById('distanceValue').textContent=r.distance_miles.toLocaleString()+' mi';
  document.getElementById('costValue').textContent=money(f.fuel_cost);
  document.getElementById('stopsValue').textContent=String(stops.length);
  const h=Math.floor(r.duration_minutes/60),m=r.duration_minutes%60;
  document.getElementById('timeValue').textContent=h?`${h}h ${m}m`:`${m} min`;
  document.getElementById('mpgValue').textContent=data.vehicle.mpg+' MPG';
  document.getElementById('rangeValue').textContent=data.vehicle.max_range_miles+' mi';
  document.getElementById('stationValue').textContent=data.nearby_station_count;
  document.getElementById('totalValue').textContent=money(f.fuel_cost);
  document.getElementById('resultStatus').textContent='ROUTE CALCULATED';
  renderStops(stops);
  markerLayer.clearLayers();
  const coords=r.geometry.coordinates.map(c=>[c[1],c[0]]);
  if(routeLayer)map.removeLayer(routeLayer);
  routeLayer=L.polyline(coords,{color:'#3999ff',weight:5,opacity:.9}).addTo(map);
  addPin(r.start.lat,r.start.lon,'Start: '+r.start.label,'#55d6ad');
  addPin(r.destination.lat,r.destination.lon,'Destination: '+r.destination.label,'#ff9b83');
  stops.forEach((s,i)=>addPin(s.lat,s.lon,`Fuel stop ${i+1}: ${s.name}<br>$${Number(s.price_per_gallon).toFixed(3)}/gal`,'#55d6ad'));
  map.fitBounds(routeLayer.getBounds(),{padding:[35,35]});
  const notice=document.getElementById('stationNotice');
  if(data.station_data_notice){notice.textContent=data.station_data_notice.message;notice.classList.remove('hidden')}
  else if(f.error){notice.textContent=f.error;notice.classList.remove('hidden')}
  else {notice.classList.add('hidden')}
}
async function checkHealth(){
  try{const res=await fetch('/api/health/');const data=await res.json();document.getElementById('apiStatus').textContent=data.ors_api_key_configured?'Connected • '+data.fuel_price_records.toLocaleString()+' price rows':'API key required';}
  catch(e){document.getElementById('apiStatus').textContent='Backend unavailable'}
}
document.getElementById('routeForm').addEventListener('submit',async e=>{
  e.preventDefault();clearError();
  const btn=document.getElementById('submitBtn');btn.disabled=true;btn.textContent='Calculating route…';
  try{
    const payload={start:document.getElementById('start').value.trim(),destination:document.getElementById('destination').value.trim(),max_range_miles:Number(document.getElementById('range').value),mpg:Number(document.getElementById('mpg').value),corridor_miles:Number(document.getElementById('corridor').value)};
    const response=await fetch('/api/optimize/',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    const data=await response.json();if(!response.ok)throw new Error(data.error||JSON.stringify(data.details||data));
    renderResult(data);
  }catch(err){showError(err.message||'Could not calculate route. Please check the API key and location names.')}
  finally{btn.disabled=false;btn.innerHTML='<span>⌕</span> Optimize route'}
});
initMap();checkHealth();
