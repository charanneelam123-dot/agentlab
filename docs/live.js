(()=>{
const el=id=>document.getElementById(id);
const status=el('statusLine'),log=el('liveLog'),run=el('run'),pick=el('pick'),budget=el('budget'),mode=el('mode');
let worker,timer,started,count;
const stop=()=>{
 clearTimeout(timer);worker?.terminate();worker=null;
 run.textContent='Run repair';pick.disabled=budget.disabled=mode.disabled=false;
};
function add(node,tag,txt,cls=''){
 const item=document.createElement(tag);item.textContent=txt;item.className=cls;node.append(item);return item
}
run.onclick=()=>{
 if(worker){stop();status.textContent='Stopped. No result recorded.';return}
 count=0;started=performance.now();log.replaceChildren();
 status.textContent='Loading Python in this tab…';run.textContent='Stop run';
 pick.disabled=budget.disabled=mode.disabled=true;
 const fail=message=>{stop();status.textContent=message};
 timer=setTimeout(()=>fail('Time limit reached. Try again or choose a different function.'),90000);
 try{worker=new Worker('worker.js')}catch{fail('This browser blocked Web Workers.');return}
 worker.onerror=()=>fail('Unable to load the repair worker. Check your connection and retry.');
 worker.onmessage=({data:d})=>{
 if(d.kind==='error'){fail('Run interrupted. '+d.message);return}
 if(d.kind==='start'){
 status.textContent='Testing candidate edits…';
 add(log,'small','Baseline · '+d.passed+'/'+d.total+' tests passed');
 add(log,'pre',d.fail);
 add(log,'p',d.options.length+' candidate edits. '+(mode.value==='learned'?'Ranked by a logistic model trained on '+d.training+' edits from other functions.':'Trying edits in generator order.'));
 }
 if(d.kind==='trial'){
 count++;
 const ok=d.extra && d.verified===d.extra;
 const row=add(log,'details','');row.open=!!ok;
 add(row,'summary','#'+count+'   '+d.passed+'/'+d.total+' passed · '+d.broken+' regressions'+(d.extra?' · '+d.verified+'/'+d.extra+' extra checks':''));
 const pre=add(row,'pre','');add(pre,'span','− '+d.edit.old+'\n','red');add(pre,'span','+ '+d.edit.new,'green');
 add(row,'p',d.fail||d.why||'All supplied and additional cases passed.')
 }
 if(d.kind==='done'){
 stop();status.textContent=(d.ok?'Verified repair':'No verified repair')+' · '+count+' tried · '+((performance.now()-started)/1000).toFixed(1)+' s including startup';
 if(!d.ok && log.lastChild)log.lastChild.open=true;
 }
 };
 worker.postMessage({name:pick.value,mode:mode.value,budget:Number(budget.value)})
};
})();
