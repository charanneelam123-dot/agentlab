const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/';
self.onmessage=async ({data:{name,mode,budget}})=>{
 try{
  importScripts(base+'pyodide.js');
  const [py,source,tasks]=await Promise.all([loadPyodide({indexURL:base}),fetch('engine.py').then(r=>r.text()),fetch('tasks.json').then(r=>r.json())]);
  const data=tasks[name];
  py.runPython(source);
  py.globals.set('packet', JSON.stringify(data));
  py.globals.set('mode',mode);
  const first=JSON.parse(py.runPython('start(json.loads(packet),mode)'));
  postMessage({kind:'start',...first,training:data.training});
  if(!first.fail)throw Error('No reproducible failure');
  for(let i=0;i<Math.min(budget,first.options.length);i++){
   py.globals.set('idx',i);
   const row=JSON.parse(py.runPython('attempt(idx)'));
   postMessage({kind:'trial',...row});
   if(row.extra && row.verified===row.extra){postMessage({kind:'done',ok:true});return}
   if(row.extra)break;
  }
  postMessage({kind:'done',ok:false});
 }catch(e){postMessage({kind:'error',message:String(e).slice(-240)})}
};
