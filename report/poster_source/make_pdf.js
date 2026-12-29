const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:2245,height:3177}});await p.goto('file://'+__dirname+'/poster.html');await p.evaluate(()=>document.fonts.ready);
console.log(JSON.stringify(await p.evaluate(()=>[...document.querySelectorAll('.c')].map(c=>[c.scrollHeight,c.clientHeight,[...c.children].reduce((a,e)=>a+e.offsetHeight,0)]))));
await p.pdf({path:__dirname+'/out.pdf',width:'594mm',height:'841mm',printBackground:true,preferCSSPageSize:true});await b.close()})()
