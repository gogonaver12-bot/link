#!/usr/bin/env bash
# 무료 효과음 합성(저작권 걱정 없음): bash voice-lab/sfx.sh <출력폴더>
set -e; D=${1:-voice-lab/sfx}; mkdir -p "$D"; A="-ar 48000 -ac 2"; f(){ ffmpeg -v error -y "$@"; }
f -f lavfi -i "anoisesrc=d=0.7:c=pink:a=0.8" -af "highpass=f=300,lowpass=f=5000,afade=t=in:d=0.35:curve=exp,afade=t=out:st=0.35:d=0.35,volume=0.9" $A "$D/whoosh.wav"
f -f lavfi -i "anoisesrc=d=1.2:c=white:a=0.6" -af "bandpass=f=1800:w=1500,afade=t=in:d=1.15,afade=t=out:st=1.15:d=0.05,volume=28dB,alimiter=limit=0.6" $A "$D/riser.wav"
f -f lavfi -i "aevalsrc='0.9*sin(2*PI*(55*t-18*t*t))*exp(-2.2*t)':d=2:s=48000" -f lavfi -i "anoisesrc=d=0.25:c=brown:a=0.9" -filter_complex "[1]lowpass=f=900,afade=t=out:d=0.25[n];[0][n]amix=inputs=2:normalize=0,aecho=0.8:0.5:60|120:0.3|0.2,alimiter=limit=0.95" $A "$D/boom.wav"
f -f lavfi -i "aevalsrc='0.8*sin(2*PI*(90*t-40*t*t))*exp(-9*t)':d=0.45:s=48000" -af "lowpass=f=600" $A "$D/thud.wav"
f -f lavfi -i "aevalsrc='0.35*(sin(2*PI*1046*t)+0.4*sin(2*PI*2092*t))*exp(-6*t)*lt(t,0.18)+0.35*(sin(2*PI*1568*(t))+0.4*sin(2*PI*3136*t))*exp(-4*(t-0.15))*gte(t,0.15)':d=0.9:s=48000" -af "aecho=0.8:0.6:90:0.3" $A "$D/chime.wav"
f -f lavfi -i "anoisesrc=d=0.45:c=white:a=0.5" -af "acrusher=bits=4:samples=30,volume='if(lt(mod(t,0.09),0.045),1,0.1)':eval=frame,highpass=f=800,afade=t=out:st=0.3:d=0.15" $A "$D/glitch.wav"
f -f lavfi -i "aevalsrc='0.5*sin(2*PI*(1200*t+300*sin(2*PI*35*t)))*exp(-3*t)':d=0.8:s=48000" -af "acrusher=bits=6:samples=4,highpass=f=200" $A "$D/zap.wav"
f -f lavfi -i "aevalsrc='0.6*sin(2*PI*(600*t+1800*t*t))*exp(-25*t)':d=0.15:s=48000" $A "$D/pop.wav"
f -f lavfi -i "aevalsrc='0.4*(sin(2*PI*1320*t)+0.3*sin(2*PI*2640*t))*exp(-5*t)':d=0.8:s=48000" $A "$D/ding.wav"
echo "sfx -> $D"
