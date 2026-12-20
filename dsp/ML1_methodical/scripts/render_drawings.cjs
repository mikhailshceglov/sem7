// Export actual Excalidraw freehand outlines, including the recorded pen pressure.
const fs=require('fs');
const path=require('path');
const strokePath=require('./freehand.cjs');
const root=path.resolve(__dirname,'..');
const records=JSON.parse(fs.readFileSync(path.join(root,'sources/manifest.json'),'utf8'));
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;');
for(const rec of records.filter(r=>r.drawing)){
  const scene=JSON.parse(fs.readFileSync(path.join(root,rec.drawing),'utf8'));
  const elements=scene.elements.filter(e=>!e.isDeleted);
  let x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity;
  const shapes=[];
  for(const e of elements){
    const pts=e.points?e.points.map(p=>[e.x+p[0],e.y+p[1]]):[[e.x,e.y],[e.x+e.width,e.y+e.height]];
    for(const p of pts){x0=Math.min(x0,p[0]-8);y0=Math.min(y0,p[1]-8);x1=Math.max(x1,p[0]+8);y1=Math.max(y1,p[1]+8);}
    const color=esc(e.strokeColor), fill=e.backgroundColor==='transparent'?'none':esc(e.backgroundColor);
    const common=`stroke="${color}" fill="${fill}" stroke-width="${e.strokeWidth}" stroke-linejoin="round" stroke-linecap="round" opacity="${e.opacity/100}"`;
    let shape='';
    if(e.type==='freedraw'){
      shape=`<path d="${strokePath(e)}" fill="${color}" stroke="none" transform="translate(${e.x} ${e.y})" opacity="${e.opacity/100}"/>`;
    }else if(e.type==='line'||e.type==='arrow'){
      shape=`<polyline points="${pts.map(p=>p.join(',')).join(' ')}" ${common}/>`;
      if(e.endArrowhead){
        const a=pts.at(-2),b=pts.at(-1),angle=Math.atan2(b[1]-a[1],b[0]-a[0]);
        const size=Math.max(8,Math.min(25,Math.hypot(b[0]-a[0],b[1]-a[1])/5));
        const wings=[-Math.PI/6,Math.PI/6].map(d=>[b[0]-size*Math.cos(angle+d),b[1]-size*Math.sin(angle+d)]);
        shape+=`<polyline points="${wings[0].join(',')} ${b.join(',')} ${wings[1].join(',')}" ${common}/>`;
      }
    }else if(e.type==='rectangle'){
      shape=`<rect x="${e.x}" y="${e.y}" width="${e.width}" height="${e.height}" ${common}/>`;
    }else if(e.type==='ellipse'){
      shape=`<ellipse cx="${e.x+e.width/2}" cy="${e.y+e.height/2}" rx="${e.width/2}" ry="${e.height/2}" ${common}/>`;
    }else if(e.type==='diamond'){
      const p=[[e.x+e.width/2,e.y],[e.x+e.width,e.y+e.height/2],[e.x+e.width/2,e.y+e.height],[e.x,e.y+e.height/2]];
      shape=`<polygon points="${p.map(p=>p.join(',')).join(' ')}" ${common}/>`;
    }else if(e.type==='image'){
      const entry=rec.embedded[e.fileId]; if(!entry)throw Error('Missing image '+e.fileId);
      const src=path.resolve(root,entry);
      const data=fs.readFileSync(src).toString('base64');
      shape=`<image x="${e.x}" y="${e.y}" width="${e.width}" height="${e.height}" xlink:href="data:image/png;base64,${data}"/>`;
    }else throw Error('Unsupported scene element '+e.type);
    shapes.push(shape);
  }
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${x1-x0}" height="${y1-y0}" viewBox="${x0} ${y0} ${x1-x0} ${y1-y0}"><rect x="${x0}" y="${y0}" width="${x1-x0}" height="${y1-y0}" fill="white"/>${shapes.join('\n')}</svg>`;
  fs.writeFileSync(path.join(root,'assets/drawings',rec.id+'.svg'),svg);
  fs.writeFileSync(path.join(root,'assets/drawings',rec.id+'-bounds.json'),JSON.stringify({x0,y0,x1,y1,elements:elements.length,freehand:elements.filter(e=>e.type==='freedraw').length}));
  console.log(rec.name,elements.length,'elements');
}
