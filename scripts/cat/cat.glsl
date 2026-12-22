// Gato negro del avatar, en 3D. Pelaje volumétrico (pelo a pelo), ojos con globo, párpados, iris con profundidad y brillo de córnea.
// Dos salidas premultiplicadas: O = color base, O2 = luz de contorno (se dosifica según tema claro u oscuro).
layout(location=1) out vec4 O2;
uniform vec4 VIEW;      // x0, y0 (esquina inferior izq.), ancho en unidades, distancia de cámara
uniform float eyeO, squint, breath, earL, earB, headY, headP, headR, lift, dil, tailT, tailA, handOn, shadowK;
uniform vec2 look; uniform vec3 hand;
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
float h31(vec3 p){p=fract(p*.3183099+vec3(.71,.113,.419));p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float ns(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float ell(vec3 p,vec3 r){float a=length(p/r),b=length(p/(r*r));return a*(a-1.)/b;}
float cap(vec3 p,vec3 a,vec3 b,float r1,float r2){vec3 pa=p-a,ba=b-a;float h=clamp(dot(pa,ba)/dot(ba,ba),0.,1.);return length(pa-ba*h)-mix(r1,r2,h);}
float tri(vec2 p,vec2 a,vec2 b,vec2 c){vec2 e0=b-a,e1=c-b,e2=a-c,v0=p-a,v1=p-b,v2=p-c;
 vec2 q0=v0-e0*clamp(dot(v0,e0)/dot(e0,e0),0.,1.),q1=v1-e1*clamp(dot(v1,e1)/dot(e1,e1),0.,1.),q2=v2-e2*clamp(dot(v2,e2)/dot(e2,e2),0.,1.);
 float s=sign(e0.x*e2.y-e0.y*e2.x);
 vec2 d=min(min(vec2(dot(q0,q0),s*(v0.x*e0.y-v0.y*e0.x)),vec2(dot(q1,q1),s*(v1.x*e1.y-v1.y*e1.x))),vec2(dot(q2,q2),s*(v2.x*e2.y-v2.y*e2.x)));
 return -sqrt(d.x)*sign(d.y);}


float smax(float a,float b,float k){return -smin(-a,-b,k);}
const vec3 EC=vec3(.395,.015,.560); const float ER=.300, EW=.268, SH=-.36, TZ=.93;
mat2 Rr,Ry,Rp;
vec3 toHead(vec3 p){ p-=vec3(0.,.50+lift+breath*.022,.25); p.xy=Rr*p.xy; p.xz=Ry*p.xz; p.yz=Rp*p.yz; return p;}
vec3 dirHead(vec3 d){ d.xy=Rr*d.xy; d.xz=Ry*d.xz; d.yz=Rp*d.yz; return d;}
vec3 toEar(vec3 p,float s){ p.x*=s; p-=vec3(.56,.52,.02); float e=(s<0.?earL:0.);
  p.xy=rot(-.10-e*.35-earB*.30)*p.xy; p.yz=rot(-.10+earB*.45)*p.yz; p.xz=rot(-.25-earB*.5)*p.xz; p.y+=.12; return p;}
float earT(vec3 e){return tri(e.xy+vec2(.16*e.y*e.y-.05*e.y,0.),vec2(-.375,-.12),vec2(.355,-.16),vec2(.03,.83));}
float earSd(vec3 p){ float d=earT(p)-.03; p.z+=.62*p.x*p.x-.10*smoothstep(-.1,.5,p.y)*(1.-smoothstep(.0,.22,abs(p.x)));
  float w=.010+.045*smoothstep(.85,.0,p.y); vec2 q=vec2(d,abs(p.z)-w); return min(max(q.x,q.y),0.)+length(max(q,0.))-.018;}

// --- párpados: x va de -1 (interior) a 1 (exterior)
float lidLo(float x){return -(.150-.055*squint)*pow(max(1.-x*x,0.),.70)-.012+.018*x;}
float lidUp(float x){return mix(lidLo(x)+.003,.205*pow(max(1.-x*x,0.),.58)+.022*x,eyeO);}
vec2 eyeUV(vec3 s){return rot(-.10)*(s.xy-EC.xy);}
float openD(vec3 s){vec2 e=eyeUV(s); float x=clamp(e.x/EW,-1.,1.); return max(max(e.y-lidUp(x),lidLo(x)-e.y),abs(e.x)-EW)*.75;}

float gMat;  // 0 pelo, 1 nariz, 3 ojo
float head(vec3 q){
  vec3 s=vec3(abs(q.x),q.yz);
  float d=ell(q,vec3(.985,.82,.85));
  d=smin(d,ell(s-vec3(.47,-.25,.28),vec3(.51,.41,.46)),.25);
  d=smin(d,ell(s-vec3(.145,-.335,.80),vec3(.205,.155,.17)),.10);
  d=smin(d,ell(q-vec3(0,-.50,.68),vec3(.19,.11,.16)),.10);
  d=smin(d,ell(q-vec3(0,-.10,.78),vec3(.115,.22,.15)),.18);
  d=smin(d,length(s-EC)-(ER+.030),.09);
  d=smin(d,earSd(toEar(q,1.)),.10); d=smin(d,earSd(toEar(q,-1.)),.10);
  if(q.z>.3&&abs(s.x-EC.x)<.42&&abs(q.y)<.42) d=smax(d,-openD(s),.022);
  return d;}
float nose(vec3 q){ q-=vec3(0,-.205,.965); vec3 s=vec3(abs(q.x),q.yz);
  float d=smin(ell(q-vec3(0,.012,0),vec3(.082,.036,.045)),ell(q-vec3(0,-.020,.002),vec3(.040,.036,.042)),.035);
  return smax(d,-ell(s-vec3(.050,-.020,.040),vec3(.011,.007,.02)),.008);}
float body(vec3 p){ float b=breath*.045;
  float d=ell(p-vec3(1.40,.20+b*.7,-.38),vec3(1.40,.62+b,.70));
  d=smin(d,ell(p-vec3(.35,.10,-.12),vec3(.86,.58,.58)),.30);
  d=smin(d,ell(p-vec3(2.62,.17,-.18),vec3(.80,.66,.72)),.28);
  d=smin(d,ell(p-vec3(2.50,.0,.36),vec3(.56,.41,.36)),.14);
  d=smin(d,cap(p,vec3(2.45,-.22,.72),vec3(1.86,-.255,.92),.13,.125),.10);
  return d;}
vec3 tailP(float t){ vec3 a=vec3(3.18,.02,-.05),b=vec3(3.62,.05,.95),c=vec3(3.58,-.45,1.16);
  if(t<.34){float k=t/.34;return mix(mix(a,b,k),mix(b,c,k),k);}
  float k=(t-.34)/.66; float sw=tailA*sin(tailT-k*2.4)*k; float cu=.34*k*k*k;
  return vec3(3.58+sw+cu*(1.+.5*sin(tailT-2.6)*tailA),-.45-1.18*k+.30*k*k*k,1.16+.04*k);}
float tail(vec3 p){ if(p.x<2.5)return max(3.05-p.x,.55); float d=1e3; vec3 pr=tailP(0.);
  for(int i=1;i<=14;i++){float t=float(i)/14.; vec3 q=tailP(t); d=smin(d,cap(p,pr,q,mix(.125,.085,t-.07),mix(.125,.085,t)),.03); pr=q;} return d;}
float paw(vec3 p,vec3 c,float spread){ vec3 q=p-c; float d=ell(q-vec3(0,.02,-.03),vec3(.212,.195,.20));
  for(int i=0;i<4;i++){float k=float(i)-1.5; d=smin(d,ell(q-vec3(k*(.098+spread*.012),-.098+.030*abs(k),.105-.02*abs(k)),vec3(.070,.102,.100)),.040);} return d;}
float bez(vec3 p,vec3 A,vec3 B,vec3 C,float ra,float rb){float d=1e3;vec3 pr=A;for(int i=1;i<=7;i++){float t=float(i)/7.;vec3 q=mix(mix(A,B,t),mix(B,C,t),t);d=smin(d,cap(p,pr,q,mix(ra,rb,t-.14),mix(ra,rb,t)),.04);pr=q;}return d;}
float arms(vec3 p){
  float d=bez(p,vec3(.72,.0,.0),vec3(.78,-.02,.75),vec3(.72,-.20,1.0),.20,.165);
  d=smin(d,paw(p,vec3(.72,-.27,1.10),0.),.07);
  vec3 rest=vec3(-.72,-.27,1.10),H=mix(rest,hand,handOn);
  vec3 el=mix(vec3(-.78,-.02,.75),vec3(mix(-.68,hand.x,.35),.02,1.36),handOn);
  return min(d,smin(bez(p,vec3(-.68,.0,.0),el,H+vec3(0,.11,-.04),.20,.155),paw(p,H,handOn),.07));}

float map(vec3 p){
  vec3 q=toHead(p); float d=head(q); gMat=0.;
  float db=min(min(body(p),tail(p)),arms(p)); d=smin(d,db,.05);
  float n=nose(q); if(n<d){d=n;gMat=1.;}
  float e=length(vec3(abs(q.x),q.yz)-EC)-ER; if(e<d){d=e;gMat=3.;}
  return d;}
vec3 nrm(vec3 p,float e){vec2 k=vec2(1,-1);return normalize(k.xyy*map(p+k.xyy*e)+k.yyx*map(p+k.yyx*e)+k.yxy*map(p+k.yxy*e)+k.xxx*map(p+k.xxx*e));}

// zona blanca dentro de la oreja, con borde de mechones
float earWhite(vec3 q){ float w=0.; for(int k=0;k<2;k++){ vec3 e=toEar(q,k==0?1.:-1.); if(e.y<-.2||e.y>1.)continue;
   float tuft=.125+.10*ns(vec3(e.x*24.,2.,3.))+.05*abs(e.x);
   w=max(w,smoothstep(.012,-.030,earT(e))*smoothstep(tuft-.03,tuft+.04,e.y)*smoothstep(-.035,.0,e.z+.62*e.x*e.x));} return w;}

// largo del pelo según la zona
float furLen(vec3 p,vec3 q){
  float hd=smoothstep(.16,.02,head(q));
  float face=mix(.062,.034,smoothstep(.35,.80,q.z)); face=mix(face,.020,smoothstep(.62,.80,q.y));
  float o=openD(vec3(abs(q.x),q.yz)); if(q.z>.3) face*=smoothstep(.012,.085,o);
  face*=smoothstep(.055,.11,length(q-vec3(0,-.205,.965)));
  float bd=mix(.085,.030,smoothstep(.75,1.05,p.z)*step(p.x,1.6)); if(p.x>3.1) bd=mix(.085,.075,smoothstep(3.1,3.5,p.x)); if(p.x>1.6&&p.x<2.2&&p.z>.7) bd=.035;
  float iv=0.; for(int k=0;k<2;k++){vec3 e=toEar(q,k==0?1.:-1.); if(e.y>.16&&e.y<1.&&e.z>-.1) iv=max(iv,smoothstep(.02,-.03,earT(e))*smoothstep(.17,.30,e.y));}
  return mix(bd,face,hd)*(1.-iv);}
vec3 flowDir(vec3 p,vec3 q){
  float hd=smoothstep(.16,.02,head(q));
  vec3 f=vec3(q.x*1.1,q.y*.75+.25,-.85); f=mix(f,vec3(q.x*1.6,-.25,-.5),smoothstep(-.12,-.4,q.y));
  vec3 g=vec3(.95,-.32,.05); if(p.x>3.25) g=vec3(.12,-1.,.05); if(p.z>.72&&p.x<1.3) g=vec3(.02,-1.,.25);
  return mix(g,f,hd);}

float mouth(vec3 q){ if(q.z<.6)return 0.; float x=abs(q.x),y=q.y+.352; float a=abs(length(vec2(x-.088,y))-.088)+smoothstep(-.012,.02,y)*.05; float b=max(x,abs(y-.030)-.052);
  return .62*smoothstep(.0125,.0045,min(a,b));}
vec3 L=normalize(vec3(-.55,.85,.80)),B1=normalize(vec3(-.92,.55,-.50)),B2=normalize(vec3(.95,.70,-.45));

vec3 eye(vec3 q,vec3 rdh,vec3 lh){
  float sd=q.x<0.?-1.:1.; vec3 c=vec3(sd*EC.x,EC.yz),n=normalize(q-c);
  vec3 g=normalize(vec3(look.x*.40-sd*.035,look.y*.34,1.));
  vec3 rf=refract(rdh,n,1./1.34),o=c+g*ER*.80; float t=dot(o-q,g)/min(dot(rf,g),-.05); vec3 pi=q+rf*max(t,0.)-o;
  vec3 gx=normalize(cross(vec3(0,1,0),g)),gy=cross(g,gx); vec2 u=vec2(dot(pi,gx),dot(pi,gy))/.222; float r=length(u),a=atan(u.y,u.x);
  // iris: fibras radiales, corona clara y borde oscuro
  vec3 col=mix(vec3(1.,.88,.36),vec3(.99,.66,.10),smoothstep(.25,.68,r)); col=mix(col,vec3(.66,.30,.03),smoothstep(.60,.97,r));
  float fb=ns(vec3(cos(a)*9.,sin(a)*9.,r*1.6))*.6+ns(vec3(cos(a)*22.,sin(a)*22.,r*2.5+5.))*.4;
  col*=.74+.52*fb; col+=vec3(.20,.16,.02)*smoothstep(.10,.0,abs(r-.50-.05*fb));
  col*=1.-.80*smoothstep(.86,1.03,r); col=mix(col,vec3(.045,.028,.018),smoothstep(1.0,1.10,r));
  // la luz entra por arriba y se junta al lado contrario
  col*=.72+.62*smoothstep(-.7,.9,dot(u,normalize(vec2(.45,-.9))));
  // pupila: ranura que se dilata
  float pw=mix(.115,.63,dil),ph=mix(.84,.72,dil);
  float pu=pow(abs(u.x)/pw,mix(1.25,2.,dil))+pow(abs(u.y)/ph,2.);
  float pm=smoothstep(1.16,.90,pu); col=mix(col,vec3(.006,.006,.010),pm);
  // sombra del párpado
  vec2 e=eyeUV(vec3(abs(q.x),q.yz)); float x=clamp(e.x/EW,-1.,1.);
  col*=mix(.26,1.,smoothstep(.0,.105,lidUp(x)-e.y))*mix(.55,1.,smoothstep(.0,.035,e.y-lidLo(x)))*mix(.5,1.,smoothstep(1.,.80,abs(x)));
  // córnea: ventana de luz, brillo chico y un poco de cielo
  vec3 R_=reflect(rdh,n); float fr=.03+.5*pow(1.-max(dot(n,-rdh),0.),4.);
  vec3 kd=normalize(vec3(-.52,.70,.92)); vec3 kx=normalize(cross(vec3(0,1,0),kd)),ky=cross(kd,kx); vec2 w=vec2(dot(R_,kx),dot(R_,ky))/max(dot(R_,kd),.05);
  float win=smoothstep(.055,.0,length(max(abs(rot(.18)*w)-vec2(.17,.21),0.))-.10)*step(0.,dot(R_,kd)); 
  col=mix(col,vec3(1.,.995,.98),win*.94);
  vec3 k2=normalize(vec3(.62,-.42,.85)); col+=vec3(.95,.92,.85)*smoothstep(.955,.992,dot(R_,k2))*.42*(1.-pm);
  col+=vec3(.35,.45,.62)*fr*smoothstep(-.2,.9,R_.y)*.9;
  return col;}

// bigotes: distancia del rayo a cada tramo (sale suave aunque midan menos de un píxel)
vec2 raySeg(vec3 ro,vec3 rd,vec3 a,vec3 b){vec3 ba=b-a,oa=ro-a;float A=dot(ba,ba),B=dot(ba,rd),C=dot(ba,oa),D_=dot(rd,oa);float s=clamp((C-B*D_)/max(A-B*B,1e-9),0.,1.);vec3 c=a+ba*s;float t=dot(c-ro,rd);return vec2(length(ro+rd*t-c),t);}

void main(){
  Rr=rot(headR);Ry=rot(headY);Rp=rot(headP);
  vec2 uv=gl_FragCoord.xy/R.x; vec2 P=VIEW.xy+uv*VIEW.z; float px=VIEW.z/R.x;
  vec3 ro=vec3(1.05,.12,VIEW.w),rd=normalize(vec3(P,1.)-ro);
  float tT=(TZ-ro.z)/rd.z; vec3 pt=ro+rd*tT; bool card=pt.y<SH; float tmax=card?tT:VIEW.w+2.2;
  vec3 rdh=dirHead(rd),lh=dirHead(L);
  vec3 C=vec3(0),RM=vec3(0); float T=1.,t=VIEW.w-2.4,tHit=1e3; const float FM=.10;
  for(int i=0;i<230;i++){
    if(t>tmax||T<.02)break;
    vec3 p=ro+rd*t; float d=map(p); float m=gMat;
    if(d>FM+.004){t+=(d-FM)*.72+.003;continue;}
    vec3 q=toHead(p); float fl=m==0.?furLen(p,q):0.;
    if(d<.0022||(m>0.&&d<.004)){                       // piel, nariz u ojo
      vec3 c; vec3 rm=vec3(0);
      if(m==3.) c=eye(q,rdh,lh);
      else{ vec3 n=nrm(p,.004); float nv=clamp(dot(n,-rd),0.,1.),df=max(dot(n,L),0.);
        if(m==1.){ c=vec3(.93,.94,.97)*(.42+.60*df)*(.55+.45*smoothstep(-.02,.03,map(p+n*.03)-.004)); c+=vec3(.5)*pow(max(dot(n,normalize(L-rd)),0.),40.); }
        else{ c=vec3(.016,.017,.022)*(.5+1.6*df); c+=vec3(.30,.33,.40)*pow(max(dot(n,normalize(L-rd)),0.),34.)*.30; rm=vec3(.52,.66,.95)*pow(1.-nv,3.)*.25;
          float ew=earWhite(q); {float s0=q.x<0.?-1.:1.;vec3 ee=toEar(q,s0); float hair=ns(vec3(ee.x*34.+ee.y*5.,ee.y*3.,1.)); float deep=smoothstep(.10,-.02,abs(ee.x+.01)-.05*(1.-ee.y))*smoothstep(.62,.05,ee.y); c=mix(c,vec3(.93,.94,.97)*(.60+.42*df)*(.84+.20*hair)*(1.-.30*deep),ew);}
          vec2 e=eyeUV(vec3(abs(q.x),q.yz)); float ax=e.x/EW; // ojo cerrado: el arco blanco del avatar
          float th=.0235*(1.-ax*ax*.80); float arc=smoothstep(th+.007,th-.006,abs(e.y-lidLo(clamp(ax,-1.,1.))+.006))*step(abs(ax),1.)*step(.3,q.z)*(1.-smoothstep(.03,.16,eyeO));
          c=mix(c,vec3(.95,.965,1.),arc); rm*=1.-arc; } }
      C+=T*c; RM+=T*rm; if(tHit>1e2)tHit=t; T=0.; break; }
    if(d>fl){t+=max((d-fl)*.6,.0035);continue;}
    // dentro del pelaje
    float st=.0062; vec3 n=nrm(p,.012); vec3 f=flowDir(p,q); f=normalize(f-n*dot(f,n)*.92);
    float h=d/fl; vec3 root=p-n*d-f*d*(1.15+.9*h);
    float a1=ns(root*58.),a2=ns(root*31.+7.),a3=ns(root*9.+3.);
    float s_=a1*.52+a2*.34+a3*.22; float den=smoothstep(h*.80+.16,h*.80+.34,s_)*(1.-h*.35);
    if(den>.003){
      vec3 Tn=normalize(f+n*(.62-.3*h)); float tl=dot(Tn,L),sl=sqrt(max(1.-tl*tl,0.)); vec3 H=normalize(L-rd); float th=dot(Tn,H),sh=sqrt(max(1.-th*th,0.));
      float nv=clamp(dot(n,-rd),0.,1.),wr=max(dot(n,L)*.75+.25,0.),ao=.30+.70*h; float var=.72+.56*a2;
      float ew=earWhite(q),hdm=step(head(q),.12);
      vec3 al=mix(vec3(.030,.032,.040)*var,vec3(.96,.97,1.)*(.86+.2*a1),ew);
      vec3 c=al*(mix(.42,.50,ew)+mix(1.9,.80,ew)*sl*wr)*ao;
      c+=(vec3(.34,.38,.47)*pow(sh,70.)*.30+vec3(.20,.21,.25)*pow(sh,14.)*.11)*wr*ao*(1.-ew);
      c=mix(c,vec3(.26,.29,.35),mouth(q)*hdm);
      float fr=pow(1.-nv,2.1);
      vec3 rm=(vec3(.52,.66,.95)*fr*(.20+1.25*max(dot(n,B1),0.))+vec3(.80,.80,.86)*fr*(.05+.80*max(dot(n,B2),0.)))*(.35+.65*h)*(1.-.7*ew)*(.65+.7*a1);
      float a=1.-exp(-den*st*150.); C+=T*a*c; RM+=T*a*rm; T*=1.-a; if(T<.5&&tHit>1e2)tHit=t; }
    t+=st*(.75+.5*h31(vec3(gl_FragCoord.xy,float(i))));
  }
  float A=1.-T;
  // bigotes y cejas
  float wa=0.; for(int s=0;s<2;s++)for(int i=0;i<3;i++){ float f=float(i)-1.,g=s==0?1.:-1.; bool br=i==3;
     vec3 a=br?vec3(.33,.30,.72):vec3(.235,-.305-f*.045,.90),b=br?vec3(.42,.62,.98):vec3(.80,-.17-f*.13,1.05),c=br?vec3(.66,.86,.86):vec3(1.40,-.33-f*.23,.70); a.x*=g;b.x*=g;c.x*=g;
     vec3 oh=toHead(ro),pr=a; for(int k=1;k<=13;k++){float u=float(k)/13.;vec3 z=mix(mix(a,b,u),mix(b,c,u),u);vec2 r=raySeg(oh,rdh,pr,z);float w=(br?.0050:.0078)*(1.-.86*u);
       float cov=clamp((w-r.x)/px+.5,0.,1.)*min(1.,2.*w/px); if(r.y<tHit+.05)wa=max(wa,cov*.85*(k==1?.75:1.));pr=z;} }
  C=mix(C,vec3(.30,.33,.38),wa); RM=mix(RM,vec3(.40,.42,.45),wa); A=A+(1.-A)*wa;
  // sombra suave sobre la tarjeta
  float sa=0.; if(card&&A<.995){ vec3 p=pt; float sh=1.,k=.05; vec3 Ls=normalize(vec3(-.34,.62,.80)); for(int i=0;i<34;i++){float d=map(p+Ls*k)-.02; sh=min(sh,5.5*d/k); k+=clamp(d*.8,.03,.22); if(sh<.01||k>2.6)break;} sh=clamp(sh,0.,1.); sa=shadowK*(1.-sh*sh*(3.-2.*sh)); }
  float A2=A+(1.-A)*sa;
  O=vec4(pow(clamp(C,0.,1.),vec3(1./1.32)),A2); O2=vec4(RM,A);
}
