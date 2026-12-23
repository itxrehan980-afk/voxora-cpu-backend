import os, io, wave, hashlib, urllib.request
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

app = FastAPI(title="Voxora CPU Backend (Piper)")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS","https://voxora-voices.netlify.app").split(","), allow_methods=["*"], allow_headers=["*"])

PIPER={"piper-ur-fasih":"ur_PK/ur_PK-fasih-medium","piper-ru-ruslan":"ru_RU/ru_RU-ruslan-medium","piper-en-amy":"en_US/en_US-amy-medium","piper-en-ryan":"en_US/en_US-ryan-medium","piper-en-alan":"en_GB/en_GB-alan-medium","piper-en-alba":"en_GB/en_GB-alba-medium","piper-hi-rohan":"hi_IN/hi_IN-rohan-medium","piper-hi-priyamvada":"hi_IN/hi_IN-priyamvada-medium","piper-ar-kareem":"ar_JO/ar_JO-kareem-medium","piper-bg-dimitar":"bg_BG/bg_BG-dimitar-medium","piper-cs-jirka":"cs_CZ/cs_CZ-jirka-medium","piper-hu-anna":"hu_HU/hu_HU-anna-medium","piper-hu-imre":"hu_HU/hu_HU-imre-medium","piper-ro-mihai":"ro_RO/ro_RO-mihai-medium"}
# rhasspy/piper-voices layout: <lang>/<locale>/<name>/<quality>/<locale>-<name>-<quality>.onnx
def model_url(path):
    locale, name = path.split("/")
    short, quality = name.rsplit("-",1)[0], name.rsplit("-",1)[1]
    voice = short.split("-",1)[1]
    return f"https://huggingface.co/rhasspy/piper-voices/resolve/main/{locale.split('_')[0]}/{locale}/{voice}/{quality}/{name}.onnx"

MODELS = Path(os.getenv("PIPER_MODELS_DIR","models")); MODELS.mkdir(exist_ok=True)
_cache={}
def get_voice(voice_id):
    if voice_id in _cache: return _cache[voice_id]
    path=PIPER[voice_id]; name=path.split("/")[1]
    onnx=MODELS/f"{name}.onnx"; cfg=MODELS/f"{name}.onnx.json"
    for dest,url in [(onnx,model_url(path)),(cfg,model_url(path)+".json")]:
        if not dest.exists():
            urllib.request.urlretrieve(url,dest)
    from piper import PiperVoice
    v=PiperVoice.load(str(onnx)); _cache.clear(); _cache[voice_id]=v; return v

def check_access(req:Request):
    hashes=[h for h in [os.getenv("VOXORA_OWNER_HASH","")]+os.getenv("VOXORA_GUEST_HASHES","").split(",") if h]
    if not hashes: return
    code=req.headers.get("X-Voxora-Access-Code","")
    if hashlib.sha256(code.encode()).hexdigest() not in hashes:
        raise HTTPException(401,"Invalid access code")

class TTS(BaseModel):
    text:str=Field(min_length=1,max_length=2000); voice_id:str="piper-en-amy"; speed:float=1.0

@app.get("/health")
def health(): return {"ok":True,"engine":"piper-cpu","voices":list(PIPER)}

@app.get("/api/voices")
def voices(): return {"voices":[{"id":k,"engine":"piper"} for k in PIPER]}

@app.get("/api/engines")
def engines(): return {"engines":[{"id":"piper","name":"Piper","hardware":"CPU","clone":False},{"id":"voxcpm2","name":"VoxCPM2","hardware":"GPU ~8GB VRAM","clone":True,"status":"gpu-host-pending"}]}

@app.post("/api/tts-multi")
@app.post("/api/tts")
def tts(req:TTS, request:Request):
    check_access(request)
    if req.voice_id not in PIPER:
        raise HTTPException(503,"This voice needs the VoxCPM2 GPU backend. Piper CPU voices (Urdu, Russian, English, Hindi, Arabic, Bulgarian, Czech, Hungarian, Romanian) work now.")
    try:
        from piper import SynthesisConfig
        voice=get_voice(req.voice_id); buf=io.BytesIO()
        with wave.open(buf,"wb") as wf:
            voice.synthesize_wav(req.text, wf, syn_config=SynthesisConfig(length_scale=1.0/max(0.5,min(2.0,req.speed))))
        return Response(buf.getvalue(),media_type="audio/wav")
    except HTTPException: raise
    except Exception as e: raise HTTPException(503,f"Piper generation failed: {e}")
