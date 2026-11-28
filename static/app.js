const $ = id => document.getElementById(id);
let report = null;
let busy = false;
let loadId = 0;
const fail = message => { $('error').textContent = message; $('error').hidden = false; };
function configText(text) {
  const value = JSON.parse(text);
  if (!value || typeof value !== 'object' || Array.isArray(value) || !Array.isArray(value.sites)) throw Error('Use a JSON object containing a sites array.');
  return value;
}
async function example() {
  const id = ++loadId;
  try {
    const response = await fetch('/example.json');
    if (!response.ok) throw Error('Could not load the example.');
    const text = await response.text();
    if (id === loadId && !busy) { $('config').value = text; $('error').hidden = true; }
  } catch (error) { fail(error.message); }
}
function cell(row, text, className) {
  const td = document.createElement('td');
  td.textContent = text;
  if (className) td.className = className;
  row.append(td);
  return td;
}
function render() {
  const rows = $('rows'); rows.replaceChildren();
  if (!report) return;
  const query = $('search').value.trim().toLowerCase();
  const sites = report.sites.filter(s => (!query || `${s.name} ${s.url}`.toLowerCase().includes(query)) && (!$('filter').value || s.status === $('filter').value));
  for (const site of sites) {
    const row = document.createElement('tr');
    const name = cell(row, site.name);
    const url = document.createElement('span'); url.className = 'url'; url.textContent = site.url; name.append(url);
    if (site.error || site.redirectTo) {
      const detail = document.createElement('span'); detail.className = 'detail'; detail.textContent = site.error || `Redirect to: ${site.redirectTo || 'No location supplied'}`; name.append(detail);
    }
    const status = cell(row, ''); const badge = document.createElement('span'); badge.className = `badge ${site.status}`; badge.textContent = site.status; status.append(badge);
    cell(row, site.http === null ? '—' : String(site.http));
    cell(row, site.ms === null ? 'No response' : `${site.ms} ms`);
    rows.append(row);
  }
  if (!sites.length) { const row=document.createElement('tr');const td=cell(row,'No sites match these filters.','empty');td.colSpan=4;rows.append(row); }
  $('summary').replaceChildren();
  for (const status of ['up','slow','redirect','down']) {
    const item = document.createElement('div'); item.className = `count ${status}`;
    const count = document.createElement('strong'); count.textContent = report.sites.filter(s=>s.status===status).length;
    item.append(count, document.createTextNode(status)); $('summary').append(item);
  }
}
$('run').onclick = async () => {
  if (busy) return;
  let config;
  try { config = configText($('config').value); } catch (error) { return fail(`Invalid site list: ${error.message}`); }
  busy = true; loadId++;
  for (const id of ['run','open','example','config']) $(id).disabled = true;
  $('error').hidden=true; $('status').textContent='Checking sites… Previous results remain visible.';
  try {
    const response=await fetch('/api/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(config)});
    const result=await response.json();
    if (!response.ok) throw Error(result.error || 'The check failed.');
    report=result; $('search').value='';$('filter').value='';render();$('download').disabled=false;
    $('status').textContent=`${report.sites.length} sites checked at ${new Date(report.checkedAt).toLocaleString()}. Slow above ${report.slowMs} ms; timeout ${report.timeoutSeconds} s.`;
  } catch(error) { fail(`${error.message} Previous results were retained.`);$('status').textContent=report?'Previous check is still displayed.':'No check completed. Fix the site list and try again.'; }
  finally { busy=false;for(const id of ['run','open','example','config'])$(id).disabled=false; }
};
$('open').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const file=$('file').files[0];$('file').value='';if(!file||busy)return;const id=++loadId;
  try { if(file.size>256*1024)throw Error('JSON files must be 256 KiB or smaller.');const text=await file.text();configText(text);if(id===loadId&&!busy){$('config').value=text;$('error').hidden=true;} }
  catch(error){fail(`${error.message} The current site list was retained.`);}
};
$('example').onclick=example;
$('search').oninput=render;$('filter').onchange=render;
$('download').onclick=()=>{
  if(!report)return;const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)+'\n'],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='site-monitor-report.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
example();
