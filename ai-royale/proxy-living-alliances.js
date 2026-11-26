// AI Royale living-alliances local proxy. Forwards OpenAI-compatible and Gemini requests; stores no keys.
const http=require('http');
const https=require('https');
const {URL}=require('url');
const PORT=8788;
const MAX_BODY=5e6;
const server=http.createServer((req,res)=>{
  let sent=false;
  const finish=(status,obj)=>{
    if(sent||res.destroyed)return;
    sent=true;
    const body=typeof obj==='string'?obj:JSON.stringify(obj);
    res.writeHead(status,{'Content-Type':'application/json','Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'POST, GET, OPTIONS','Access-Control-Allow-Headers':'Content-Type, Authorization'});
    res.end(body);
  };
  if(req.method==='OPTIONS'){
    res.writeHead(204,{'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'POST, GET, OPTIONS','Access-Control-Allow-Headers':'Content-Type, Authorization'});
    sent=true;return res.end();
  }
  if(req.method==='GET'&&req.url==='/health')return finish(200,{ok:true,service:'ai-royale-living-alliances'});
  if(req.method!=='POST'||req.url!=='/chat')return finish(404,{error:'not found'});
  let data='';
  let upstream=null;
  res.on('close',()=>{if(!res.writableEnded&&upstream&&!upstream.destroyed)upstream.destroy();});
  req.on('aborted',()=>{if(upstream&&!upstream.destroyed)upstream.destroy();});
  req.on('data',chunk=>{data+=chunk;if(data.length>MAX_BODY)req.destroy();});
  req.on('error',()=>finish(400,{error:'request error'}));
  req.on('end',()=>{
    let p;try{p=JSON.parse(data);}catch(e){return finish(400,{error:'invalid JSON body'});}
    const {baseUrl,apiKey,model,messages,temperature,max_tokens,format,jsonMode}=p||{};
    if(!baseUrl||!apiKey||!model||!Array.isArray(messages))return finish(400,{error:'baseUrl, apiKey, model and messages are required'});
    let target,body,headers={'Content-Type':'application/json','Connection':'close'};
    try{
      if(format==='gemini'){
        const systemText=messages.filter(m=>m.role==='system').map(m=>String(m.content||'')).join('\n\n');
        const contents=messages.filter(m=>m.role!=='system').map(m=>({role:m.role==='assistant'?'model':'user',parts:[{text:String(m.content||'')}]}));
        target=baseUrl.replace(/\/+$/,'')+'/models/'+encodeURIComponent(model)+':generateContent';
        const generationConfig={temperature:temperature==null?.7:temperature,maxOutputTokens:max_tokens||350};
        if(jsonMode)generationConfig.responseMimeType='application/json';
        body=JSON.stringify({contents,generationConfig,...(systemText?{systemInstruction:{parts:[{text:systemText}]}}:{})});
        headers['x-goog-api-key']=apiKey;
      }else{
        target=baseUrl.replace(/\/+$/,'')+(p.path||'/chat/completions');
        const payload={model,messages,temperature:temperature==null?.7:temperature,max_tokens:max_tokens||350,stream:false};
        if(jsonMode)payload.response_format={type:'json_object'};
        body=JSON.stringify(payload);
        headers.Authorization='Bearer '+apiKey;
      }
      const u=new URL(target),lib=u.protocol==='https:'?https:http;
      headers['Content-Length']=Buffer.byteLength(body);
      upstream=lib.request(u,{method:'POST',agent:false,timeout:14000,headers},pres=>{
        let response='';
        pres.on('data',chunk=>response+=chunk);
        pres.on('end',()=>{
          let parsed;try{parsed=JSON.parse(response);}catch(e){parsed={raw:response.slice(0,500)};}
          if(format==='gemini'&&(pres.statusCode||500)<300){
            const candidate=parsed.candidates&&parsed.candidates[0];
            const content=candidate&&candidate.content&&Array.isArray(candidate.content.parts)?candidate.content.parts.filter(x=>typeof x.text==='string').map(x=>x.text).join(''):'';
            return finish(pres.statusCode||200,{choices:candidate?[{index:0,message:{role:'assistant',content},finish_reason:candidate.finishReason||null}]:[],usage:parsed.usageMetadata||null,model});
          }
          finish(pres.statusCode||500,parsed);
        });
        pres.on('error',()=>finish(502,{error:'upstream read error'}));
      });
      upstream.on('error',e=>finish(502,{error:'upstream error: '+e.message}));
      upstream.on('timeout',()=>{upstream.destroy();finish(504,{error:'upstream timeout'});});
      upstream.write(body);upstream.end();
    }catch(e){finish(400,{error:'bad request: '+e.message});}
  });
});
server.listen(PORT,'127.0.0.1',()=>console.log('AI Royale living-alliances proxy listening on http://127.0.0.1:'+PORT));