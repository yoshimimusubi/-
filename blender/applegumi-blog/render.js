// player.html を 1 コマずつ撮って動画（音なし）にする
// node render.js <work/key> <out.mp4> [--from f --to f]   node render.js <work/key> <dir> --stills 10,200,400
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),{spawn}=require('child_process');
const a=process.argv.slice(2),opt=n=>{const i=a.indexOf(n);return i<0?null:a[i+1]},root=path.resolve(process.env.PLAYER_ROOT||__dirname);
(async()=>{const tl=JSON.parse(fs.readFileSync(path.join(a[0],'timeline.json'))),b=await chromium.launch({args:['--allow-file-access-from-files']}),p=await b.newPage({viewport:{width:1920,height:1080}});
p.on('pageerror',e=>console.log('ERR',e.message));await p.goto('file://'+root+'/player.html'+(opt('--draft')?'?draft=1':''));console.log(tl.key,JSON.stringify(await p.evaluate(t=>init(t),tl)));
const shot=async f=>{await p.evaluate(f=>new Promise(r=>{seek(f);requestAnimationFrame(()=>r())}),f);return p.screenshot({type:'jpeg',quality:96})};
if(opt('--stills')){fs.mkdirSync(a[1],{recursive:true});for(const f of opt('--stills').split(',')){fs.writeFileSync(path.join(a[1],`${tl.key}_${String(f).padStart(4,'0')}.jpg`),await shot(+f))}}
else{const s=+(opt('--from')||0),e=+(opt('--to')||tl.frames),ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',String(tl.fps),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-r',String(tl.fps),a[1]],{stdio:['pipe','inherit','inherit']});
const t0=Date.now();for(let f=s;f<e;f++){const j=await shot(f);if(!ff.stdin.write(j))await new Promise(r=>ff.stdin.once('drain',r));if((f-s)%300===299)console.log(tl.key,f+1,((Date.now()-t0)/(f-s+1)).toFixed(0)+'ms/f')}
ff.stdin.end();await new Promise(r=>ff.on('close',r));console.log(tl.key,'DONE',e-s)}await b.close()})().catch(e=>{console.error(e);process.exit(1)});
