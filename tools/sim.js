// NMAC simulator for the browser: a direct port of src/nmac/sim.py.
// One copy, inlined by tools/explorer/build.py and tools/board/build.py at the /*SIM*/ marker.
function rng(seed){let a=seed>>>0;return()=>{a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296;};}
function normals(r){let u=0;while(u===0)u=r();const v=r();const m=Math.sqrt(-2*Math.log(u));return [m*Math.cos(2*Math.PI*v),m*Math.sin(2*Math.PI*v)];}
function novelty(p,x){return x.novel*Math.exp(-p.lam*x.tau)*(1-p.kappa_w*x.warning)*(1-p.kappa_c*x.counter);}
// One engagement with fixed random draws d=[za,zb,eclose,zdepth].
function run(p,x,d){
 const nu=novelty(p,x);
 const a=F.a0*Math.exp(F.sigma_ab*d[0]), b=F.b0*Math.exp(F.sigma_ab*d[1]);
 const a0=x.fr; let A=a0, D=1-p.phi0*nu; const beta=F.beta0*(1-p.psi*nu);
 let broke=(1-D)>=beta; const dt=F.t_max/F.n_steps;
 if(!broke){for(let s=0;s<F.n_steps;s++){
   const am=A-0.5*dt*b*D, dm=D-0.5*dt*a*A;
   A=Math.max(A-dt*b*dm,0); D=Math.max(D-dt*a*am,0);
   if((1-D)>=beta){broke=true;break;}
   if((a0-A)/a0>=F.beta_a)break;}}
 const dl=1-D; let depth;
 if(broke) depth=Math.min(x.od,F.d_break+F.v0*x.reserves*F.t_close*d[2]);
 else depth=F.d_creep*Math.min(dl/beta,1);
 const exploited=broke&&depth>=F.d_zone;
 return {broke,exploited,depth:depth*Math.exp(F.sigma_depth*d[3]),nu};
}
// Common random numbers: one fixed table of draws for every scenario.
const NMAX=4000; const DRAWS=(()=>{const r=rng(20251118),out=[];for(let i=0;i<NMAX;i++){const [z1,z2]=normals(r);const [z3]=normals(r);let u=0;while(u===0)u=r();out.push([z1,z2,-Math.log(u),z3]);}return out;})();
function stats(p,x,n){let b=0,e=0;const ds=new Float64Array(n);for(let i=0;i<n;i++){const o=run(p,x,DRAWS[i]);b+=o.broke;e+=o.exploited;ds[i]=o.depth;}ds.sort();
 const q=f=>ds[Math.min(n-1,Math.floor(f*n))];return {pb:b/n,pe:e/n,d50:q(.5),d10:q(.1),d90:q(.9),ds};}
function pBreak(p,x,n){let b=0;for(let i=0;i<n;i++)b+=run(p,x,DRAWS[i]).broke;return b/n;}

function inputs(o={}){const s={...S,...o};return {novel:s.novel,tau:s.tau,warning:s.warning/3,counter:s.counter/3,fr:s.fr,reserves:s.reserves/3,od:s.od};}

