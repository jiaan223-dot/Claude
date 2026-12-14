// Renders insect_war.html to a 1080x1920 MP4 with the phonk soundtrack.
// Usage: node render_insect_war.js out.mp4
const {chromium}=require('playwright');const {spawn,execFileSync}=require('child_process');const path=require('path');const fs=require('fs');
const out=process.argv[2]||'insect_war.mp4';const FPS=30;const raw=out.replace(/\.mp4$/,'_raw.mp4');
(async()=>{
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:540,height:960}});
 p.on('pageerror',e=>{console.error('page error:',e.message);process.exit(1)});
 await p.goto('file://'+path.resolve(__dirname,'insect_war.html')+'?render');await p.evaluate(()=>document.fonts.ready);
 const info=await p.evaluate(()=>__iw.plan());
 console.log('rounds',JSON.stringify(info.rounds),'total',(info.total/FPS).toFixed(1)+'s');
 const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',String(FPS),'-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','23','-preset','medium',raw]);
 const t0=Date.now();
 for(let f=0;f<info.total;f++){
  const d=await p.evaluate(f=>__iw.frame(f),f);
  if(!ff.stdin.write(Buffer.from(d.split(',')[1],'base64')))await new Promise(r=>ff.stdin.once('drain',r));
  if(f%30===0||f===info.total-1){const k=(f+1)/info.total,el=(Date.now()-t0)/1000,eta=el/k-el,n=Math.round(k*30);
   console.log(`[${'#'.repeat(n)}${'-'.repeat(30-n)}] ${(k*100).toFixed(1).padStart(5)}%  frame ${f+1}/${info.total}  elapsed ${(el/60).toFixed(1)} min  ETA ${(eta/60).toFixed(1)} min`)}
 }
 ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();
 const tl=out.replace(/\.mp4$/,'_timeline.json'),wav=out+'.wav';
 fs.writeFileSync(tl,JSON.stringify(info.timeline));
 execFileSync('python3',[path.resolve(__dirname,'phonk.py'),wav,tl],{stdio:'inherit'});
 execFileSync('ffmpeg',['-y','-loglevel','error','-i',raw,'-i',wav,'-c:v','copy','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out],{stdio:'inherit'});
 fs.unlinkSync(raw);fs.unlinkSync(wav);fs.unlinkSync(tl);
 console.log('wrote final',out);
})();
