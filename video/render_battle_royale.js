// Renders battle_royale.html to a 1080x1920 MP4 by stepping the sim frame by frame.
// Usage: node render_battle_royale.js out.mp4 [enemies] [heroPower%] [wantHeroWin: yes|no|any]
const {chromium}=require('playwright');const {spawn}=require('child_process');const path=require('path');
const [out='battle_royale.mp4',cnt='60',pow='100',want='any']=process.argv.slice(2);const FPS=30;
(async()=>{
 const b=await chromium.launch();const p=await b.newPage();
 await p.goto('file://'+path.resolve(__dirname,'battle_royale.html'));await p.evaluate(()=>document.fonts.ready);
 // retry until the outcome matches what was asked for
 for(let attempt=0;attempt<25;attempt++){
  await p.evaluate(([cnt,pow])=>__br.start({cnt,pow}),[cnt,pow]);
  let endT=null,i=0;
  const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',String(FPS),'-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-preset','medium','-movflags','+faststart',out]);
  let result;
  while(true){
   const r=await p.evaluate(dt=>{__br.tick(dt);return [__br.info(),document.getElementById('cv').toDataURL('image/jpeg',.92)]},1/FPS);
   ff.stdin.write(Buffer.from(r[1].split(',')[1],'base64'));i++;
   if(r[0].state==='end'&&endT===null){endT=i;result=r[0]}
   if(endT!==null&&i-endT>FPS*3.5)break;
   if(i>FPS*120)break;
  }
  ff.stdin.end();await new Promise(res=>ff.on('close',res));
  const heroWon=result&&result.hero;
  console.log(`attempt ${attempt+1}: ${(i/FPS).toFixed(1)}s, hero ${heroWon?'won':'lost'}, kills ${result&&result.kills}`);
  if(want==='any'||((want==='yes')===!!heroWon&&result.kills>=10))break;
 }
 await b.close();
})();
