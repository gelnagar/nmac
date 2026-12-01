// The model in pictures: small figures drawn by the same simulator and fitted values as the explorer.
// Built into out/thread.js by tools/thread/build.py. A page asks for a figure with <figure data-fig="novelty">
// (novelty, shock, fight, outcome, window) and for the shared controls with <div data-thread-controls>.
(function () {
const M = {"fixed":{"a0":0.05,"b0":0.15,"beta0":0.4,"beta_a":0.3,"v0":10.0,"t_close":1.0,"d_break":3.0,"d_creep":1.5,"d_zone":8.0,"sigma_ab":0.25,"sigma_depth":0.15,"t_max":10.0,"n_steps":100},"fits":{"fixed":{"lam":0.08314021927347909,"phi0":0.025028399264319993,"psi":0.585643598683677,"kappa_w":0.5602421915980251,"kappa_c":0.5},"fixed_window_months":4.59,"fitted":{"lam":0.034206272155246104,"phi0":0.13581018735809153,"psi":0.8779139839725711,"kappa_w":0.9573668981992101,"kappa_c":0.9829745326064927},"fitted_window_months":24.0},"reference":{"force_ratio":1.5,"warning":0.0,"counter":0.0,"reserves":0.3333333333333333,"objective_depth_km":8.0},"cases":[{"id":"artois15-0509-d01","name":"Aubers Ridge, 1st Division","date":"1915-05-09","campaign":"artois-1915","kind":"novel","features":{"method":"barrage","months_since_first_use":2.0,"warning":0,"countermeasures":3,"force_ratio":0.89,"reserves_in_reach":3,"objective_depth_km":2.74},"observed":{"broke":false,"exploited":false,"depth_km":0.0},"model":{"p_broke":0.0,"p_exploited":0.0,"depth_median":0.42}},{"id":"artois15-0509-d08","name":"Aubers Ridge, 8th Division","date":"1915-05-09","campaign":"artois-1915","kind":"novel","features":{"method":"barrage","months_since_first_use":2.0,"warning":0,"countermeasures":3,"force_ratio":4.38,"reserves_in_reach":3,"objective_depth_km":2.73},"observed":{"broke":false,"exploited":false,"depth_km":0.27},"model":{"p_broke":1.0,"p_exploited":0.0,"depth_median":2.73}},{"id":"artois15-0509-dme","name":"Aubers Ridge, Meerut Division","date":"1915-05-09","campaign":"artois-1915","kind":"novel","features":{"method":"barrage","months_since_first_use":2.0,"warning":0,"countermeasures":3,"force_ratio":1.33,"reserves_in_reach":3,"objective_depth_km":2.74},"observed":{"broke":false,"exploited":false,"depth_km":0.0},"model":{"p_broke":0.076,"p_exploited":0.0,"depth_median":0.9}},{"id":"festubert15-0515-d02","name":"Festubert 15 May, 2nd Division","date":"1915-05-15","campaign":"festubert-1915","kind":"control","features":{"method":"none","months_since_first_use":0.0,"warning":0,"countermeasures":0,"force_ratio":4.55,"reserves_in_reach":1,"objective_depth_km":0.91},"observed":{"broke":true,"exploited":false,"depth_km":0.27},"model":{"p_broke":1.0,"p_exploited":0.0,"depth_median":0.91}},{"id":"festubert15-0515-dme","name":"Festubert 15 May, Meerut Division","date":"1915-05-15","campaign":"festubert-1915","kind":"control","features":{"method":"none","months_since_first_use":0.0,"warning":0,"countermeasures":0,"force_ratio":4.55,"reserves_in_reach":1,"objective_depth_km":0.91},"observed":{"broke":false,"exploited":false,"depth_km":0.0},"model":{"p_broke":1.0,"p_exploited":0.0,"depth_median":0.91}},{"id":"loos15-0925-d01","name":"Loos, 1st Division","date":"1915-09-25","campaign":"loos-1915","kind":"novel","features":{"method":"chemical","months_since_first_use":5.1,"warning":0,"countermeasures":2,"force_ratio":5.33,"reserves_in_reach":2,"objective_depth_km":12.88},"observed":{"broke":true,"exploited":false,"depth_km":3.5},"model":{"p_broke":1.0,"p_exploited":0.49,"depth_median":7.83}},{"id":"loos15-0925-d02","name":"Loos, 2nd Division","date":"1915-09-25","campaign":"loos-1915","kind":"novel","features":{"method":"chemical","months_since_first_use":5.1,"warning":3,"countermeasures":3,"force_ratio":2.0,"reserves_in_reach":2,"objective_depth_km":2.16},"observed":{"broke":false,"exploited":false,"depth_km":0.0},"model":{"p_broke":0.655,"p_exploited":0.0,"depth_median":1.96}},{"id":"loos15-0925-d07","name":"Loos, 7th Division","date":"1915-09-25","campaign":"loos-1915","kind":"novel","features":{"method":"chemical","months_since_first_use":5.1,"warning":0,"countermeasures":2,"force_ratio":5.33,"reserves_in_reach":2,"objective_depth_km":3.22},"observed":{"broke":true,"exploited":false,"depth_km":3.2},"model":{"p_broke":1.0,"p_exploited":0.0,"depth_median":3.22}},{"id":"loos15-0925-d09","name":"Loos, 9th Division","date":"1915-09-25","campaign":"loos-1915","kind":"novel","features":{"method":"chemical","months_since_first_use":5.1,"warning":0,"countermeasures":2,"force_ratio":5.33,"reserves_in_reach":2,"objective_depth_km":3.22},"observed":{"broke":true,"exploited":false,"depth_km":1.0},"model":{"p_broke":1.0,"p_exploited":0.0,"depth_median":3.22}},{"id":"loos15-0925-d15","name":"Loos, 15th Division","date":"1915-09-25","campaign":"loos-1915","kind":"novel","features":{"method":"chemical","months_since_first_use":5.1,"warning":0,"countermeasures":2,"force_ratio":5.33,"reserves_in_reach":2,"objective_depth_km":12.88},"observed":{"broke":true,"exploited":false,"depth_km":3.2},"model":{"p_broke":1.0,"p_exploited":0.469,"depth_median":7.71}},{"id":"loos15-0925-d47","name":"Loos, 47th Division","date":"1915-09-25","campaign":"loos-1915","kind":"novel","features":{"method":"chemical","months_since_first_use":5.1,"warning":0,"countermeasures":2,"force_ratio":1.67,"reserves_in_reach":2,"objective_depth_km":1.0},"observed":{"broke":true,"exploited":false,"depth_km":1.0},"model":{"p_broke":0.486,"p_exploited":0.0,"depth_median":1.04}},{"id":"loos15-1013-d01","name":"Hohenzollern Redoubt, 1st Division","date":"1915-10-13","campaign":"loos-1915","kind":"novel","features":{"method":"chemical","months_since_first_use":5.7,"warning":0,"countermeasures":2,"force_ratio":0.61,"reserves_in_reach":0,"objective_depth_km":0.27},"observed":{"broke":false,"exploited":false,"depth_km":0.0},"model":{"p_broke":0.0,"p_exploited":0.0,"depth_median":0.22}},{"id":"nchap15-0310-d08","name":"Neuve Chapelle, 8th Division","date":"1915-03-10","campaign":"neuve-chapelle-1915","kind":"novel","features":{"method":"barrage","months_since_first_use":0.0,"warning":0,"countermeasures":0,"force_ratio":1.75,"reserves_in_reach":3,"objective_depth_km":0.91},"observed":{"broke":true,"exploited":false,"depth_km":0.91},"model":{"p_broke":0.982,"p_exploited":0.0,"depth_median":0.91}},{"id":"nchap15-0310-dme","name":"Neuve Chapelle, Meerut Division","date":"1915-03-10","campaign":"neuve-chapelle-1915","kind":"novel","features":{"method":"barrage","months_since_first_use":0.0,"warning":0,"countermeasures":0,"force_ratio":1.33,"reserves_in_reach":3,"objective_depth_km":1.61},"observed":{"broke":true,"exploited":false,"depth_km":0.91},"model":{"p_broke":0.702,"p_exploited":0.0,"depth_median":1.52}},{"id":"somme16-0701-d18","name":"Carnoy 1 July 1916, 18th Division","date":"1916-07-01","campaign":"somme-1916","kind":"novel","features":{"method":"flame","months_since_first_use":16.1,"warning":0,"countermeasures":0,"force_ratio":2.67,"reserves_in_reach":2,"objective_depth_km":1.82},"observed":{"broke":true,"exploited":false,"depth_km":1.82},"model":{"p_broke":0.989,"p_exploited":0.0,"depth_median":1.82}},{"id":"somme16-0701q-d30","name":"Montauban 1 July 1916, 30th Division","date":"1916-07-01","campaign":"somme-1916","kind":"control","features":{"method":"none","months_since_first_use":0.0,"warning":0,"countermeasures":0,"force_ratio":2.67,"reserves_in_reach":2,"objective_depth_km":1.83},"observed":{"broke":true,"exploited":false,"depth_km":1.82},"model":{"p_broke":0.967,"p_exploited":0.0,"depth_median":1.82}},{"id":"ypres15-0422-f45","name":"Ypres 22 April, French 45th (Algerian) Division","date":"1915-04-22","campaign":"ypres-1915","kind":"novel","features":{"method":"chemical","months_since_first_use":0.0,"warning":2,"countermeasures":0,"force_ratio":2.4,"reserves_in_reach":1,"objective_depth_km":1.61},"observed":{"broke":true,"exploited":true,"depth_km":1.61},"model":{"p_broke":0.994,"p_exploited":0.0,"depth_median":1.61}},{"id":"ypres15-0422-f87","name":"Ypres 22 April, French 87th Territorial Division","date":"1915-04-22","campaign":"ypres-1915","kind":"novel","features":{"method":"chemical","months_since_first_use":0.0,"warning":2,"countermeasures":0,"force_ratio":4.0,"reserves_in_reach":1,"objective_depth_km":1.61},"observed":{"broke":true,"exploited":true,"depth_km":1.61},"model":{"p_broke":1.0,"p_exploited":0.0,"depth_median":1.61}}]};
const F = M.fixed;
const S = { novel: 1, tau: 0, fr: 1.5, warning: 0, counter: 0, reserves: 1, od: 8, fit: "fixed", row: "" };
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


// One engagement, step by step, with the same arithmetic as run(): the path of both sides and how it ends.
function trace(p, x, d) {
  const nu = novelty(p, x), a = F.a0 * Math.exp(F.sigma_ab * d[0]), b = F.b0 * Math.exp(F.sigma_ab * d[1]);
  const a0 = x.fr, beta = F.beta0 * (1 - p.psi * nu), dt = F.t_max / F.n_steps;
  let A = a0, D = 1 - p.phi0 * nu, end = (1 - D) >= beta ? "break" : null;
  const pts = [[0, 1, D]];
  if (!end) for (let s = 0; s < F.n_steps; s++) {
    const am = A - 0.5 * dt * b * D, dm = D - 0.5 * dt * a * A;
    A = Math.max(A - dt * b * dm, 0); D = Math.max(D - dt * a * am, 0);
    pts.push([(s + 1) * dt, A / a0, D]);
    if ((1 - D) >= beta) { end = "break"; break; }
    if ((a0 - A) / a0 >= F.beta_a) { end = "stop"; break; }
  }
  return { pts, end: end || "none", beta, nu };
}

const css = `
:root{--ka:var(--atk,#b0261d);--kd:var(--def,#1f5f9a);--kn:var(--c2,#a8660f);--ko:var(--obj,#2e6a3a)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--ka:var(--atk,#f07064);--kd:var(--def,#79acd0);--kn:var(--c2,#e5a653);--ko:var(--obj,#74c283)}}
.ka{color:var(--ka)}.kd{color:var(--kd)}.kn{color:var(--kn)}
figure.tf{margin:0;display:grid;gap:8px;min-width:0}
figure.tf svg{display:block;width:100%;height:auto;max-width:640px;margin:0 auto;overflow:visible}
figure.tf svg text{font-size:13px;fill:currentColor;font-family:inherit}
figure.tf svg .m{opacity:.72}
@media (max-width:520px){figure.tf svg text{font-size:16px}}
figure.tf figcaption{font-size:15px;line-height:1.45;max-width:62ch;margin:0 auto;text-align:left;text-indent:0}
figure.tf figcaption b{font-weight:700}
.tctl{display:grid;gap:10px 18px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));align-items:end;padding:14px 16px;border:1px solid currentColor;font-size:14px}
.tctl label{display:grid;gap:4px;font-weight:700}
.tctl select,.tctl input[type=range]{width:100%;font:inherit;font-weight:400;min-width:0}
.tctl output{font-weight:400}
.tctl .seg{display:flex}.tctl .seg button{flex:1;padding:6px 6px;cursor:pointer}
.tctl .key{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:4px 18px;font-size:13.5px}
.tctl .key i{display:inline-block;width:18px;height:4px;vertical-align:middle;margin-right:6px;background:currentColor}
.tctl .links{grid-column:1/-1;font-size:13.5px}
.tpar{display:grid;gap:0}
.tpar h3{margin:0 0 6px}
.tpar .tpn{margin:18px 0 8px;max-width:65ch;text-indent:0;text-align:left;font-size:16px}
.tpar .tp{display:grid;grid-template-columns:4.4em minmax(0,1.5fr) minmax(0,1fr);gap:4px 16px;align-items:baseline;padding:9px 0;border-top:1px solid currentColor;font-size:15.5px;line-height:1.4}
.tpar .tp>b{font-size:20px;font-style:italic;font-weight:700}
.tpar .tp>b sub{font-size:.62em}
.tpar .tp .v{display:grid;gap:3px;font-size:14.5px}
.tpar .tp .v i{font-style:normal;font-weight:700;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;display:block;opacity:.75}
@media (max-width:620px){.tpar .tp{grid-template-columns:3.4em minmax(0,1fr)}.tpar .tp .v{grid-column:2}}
`;
document.head.insertAdjacentHTML("beforeend", `<style>${css}</style>`);

const pct = v => Math.round(v * 100) + "%";
const P = () => M.fits[S.fit];
const rowOf = () => M.cases.find(c => c.id === S.row) || null;
const LEVEL = { warning: ["no warning", "vague warning", "specific warning, partly acted on", "specific warning, acted on"],
  counter: ["no countermeasures", "improvised countermeasures", "countermeasures issued but incomplete", "full, trained countermeasures"] };

function frame(W, H, body, label) { return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${label}">${body}</svg>`; }
const line = (x1, y1, x2, y2, c, w = 1, dash = "", o = 1) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c}" stroke-width="${w}"${dash ? ` stroke-dasharray="${dash}"` : ""} opacity="${o}"/>`;
const text = (x, y, s, a = "start", cls = "", fill = "") => `<text x="${x}" y="${y}" text-anchor="${a}"${cls ? ` class="${cls}"` : ""}${fill ? ` style="fill:${fill}"` : ""}>${s}</text>`;
const poly = (pts, c, w = 2.5, dash = "", o = 1) => `<polyline points="${pts.map(p => p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" ")}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"${dash ? ` stroke-dasharray="${dash}"` : ""} opacity="${o}"/>`;

const FIG = {
  // How much of the first-use effect is left: time alone, then warning and countermeasures.
  novelty() {
    const p = P(), x = inputs(), W = 560, H = 230, L = 46, R = 16, T = 14, B = 40;
    const X = t => L + (W - L - R) * t / 24, Y = v => T + (H - T - B) * (1 - v);
    const cut = (1 - p.kappa_w * x.warning) * (1 - p.kappa_c * x.counter);
    let g = "";
    for (const v of [0, .5, 1]) g += line(L, Y(v), W - R, Y(v), "currentColor", 1, "", .18) + text(L - 7, Y(v) + 4, pct(v), "end", "m");
    for (const t of [0, 6, 12, 18, 24]) g += text(X(t), H - 20, t, "middle", "m");
    g += text((L + W - R) / 2, H - 3, "months since the method was first used (τ)", "middle", "m");
    const ts = Array.from({ length: 97 }, (_, i) => i / 4);
    g += poly(ts.map(t => [X(t), Y(Math.exp(-p.lam * t))]), "var(--kn)", 1.5, "5 4", .8);
    g += poly(ts.map(t => [X(t), Y(Math.exp(-p.lam * t) * cut)]), "var(--kn)", 3);
    const nu = x.novel ? Math.exp(-p.lam * x.tau) * cut : 0, tx = X(Math.min(24, x.tau));
    if (x.novel) {
      g += line(tx, Y(0), tx, Y(nu), "currentColor", 1, "3 3", .6) + `<circle cx="${tx}" cy="${Y(nu)}" r="6" fill="var(--kn)" stroke="currentColor" stroke-width="1.5"/>`;
      const right = tx < W - 150;
      g += text(tx + (right ? 11 : -11), Y(nu) - 9, `ν = ${nu.toFixed(2)}`, right ? "start" : "end", "", "var(--kn)");
    }
    const cap = !x.novel ? "This attack used no new method, so its novelty ν is zero and the rest of the model is an ordinary fight."
      : `<b>${pct(nu)} of the first-use effect is left.</b> After ${x.tau.toFixed(1)} months, time alone leaves ${pct(Math.exp(-p.lam * x.tau))} (dashed line). With ${LEVEL.warning[S.warning]} and ${LEVEL.counter[S.counter]}, the solid line applies.`;
    return [frame(W, H, g, "Novelty left by months since first use"), cap];
  },
  // The two places novelty enters: defenders out of action at the start, and a lower breaking point.
  shock() {
    const p = P(), x = inputs(), nu = novelty(p, x), W = 560, H = 190, L = 16, R = 16, bw = W - L - R;
    const out = p.phi0 * nu, beta = F.beta0 * (1 - p.psi * nu), X = v => L + bw * v;
    let g = `<defs><pattern id="tfh" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="var(--kn)" stroke-width="3"/></pattern></defs>`;
    g += text(L, 16, "Shock: defenders at the start of the fight (D₀)", "start", "m");
    g += `<rect x="${L}" y="24" width="${bw * (1 - out)}" height="26" fill="var(--kd)"/>`;
    g += `<rect x="${X(1 - out)}" y="24" width="${Math.max(bw * out, 0)}" height="26" fill="url(#tfh)" stroke="var(--kn)"/>`;
    g += `<rect x="${L}" y="24" width="${bw}" height="26" fill="none" stroke="currentColor"/>`;
    g += text(L + 8, 42, `${pct(1 - out)} fit to fight`, "start", "", "var(--bg,#fff)");
    if (out > 0.004) g += text(W - R, 66, `${(out * 100).toFixed(1)}% out of action`, "end", "", "var(--kn)");
    g += text(L, 88, "Panic: the share of losses at which the defenders break (β)", "start", "m");
    g += line(L, 132, W - R, 132, "currentColor", 1.5);
    for (const v of [0, .25, .5, .75, 1]) g += line(X(v), 127, X(v), 137, "currentColor", 1) + text(X(v), 154, pct(v), v === 0 ? "start" : v === 1 ? "end" : "middle", "m");
    const pin = (v, c, lab, up) => `<path d="M${X(v)},132 l-6,-13 h12z" fill="${c}"/>` + text(X(v), up ? 112 : 176, lab, v > .6 ? "end" : "middle", "", c);
    if (nu > 0.005) {
      g += `<path d="M${X(F.beta0) - 8},125 H${X(beta) + 12}" stroke="var(--kn)" stroke-width="2" fill="none"/><path d="M${X(beta) + 5},125 l8,-4 v8z" fill="var(--kn)"/>`;
      g += `<path d="M${X(F.beta0)},132 l-6,-13 h12z" fill="none" stroke="var(--kd)" stroke-width="1.5"/>` + text(X(F.beta0), 176, `ordinary: ${pct(F.beta0)}`, "middle", "m");
      g += pin(beta, "var(--kd)", `with the method: ${pct(beta)}`, true);
    } else g += pin(F.beta0, "var(--kd)", `breaks at ${pct(F.beta0)} losses`, true);
    const cap = nu < 0.005 ? "With no novelty left, every defender is in the line and they hold until 40% are lost. Nothing of the method remains."
      : `<b>The method does two things, and only these two.</b> It puts ${(out * 100).toFixed(1)}% of the defenders out of action before the fight, and it makes the rest give way at ${pct(beta)} losses, down from ${pct(F.beta0)}.`;
    return [frame(W, H, g, "Shock and panic"), cap];
  },
  // The fight: both sides wear down; whichever limit is reached first decides it.
  fight() {
    const p = P(), x = inputs(), W = 560, H = 260, L = 46, R = 120, T = 14, B = 38;
    const X = t => L + (W - L - R) * t / F.t_max, Y = v => T + (H - T - B) * (1 - v) / .6;   // shows 100% down to 40%
    const mid = trace(p, x, [0, 0, 1, 0]), dBreak = 1 - mid.beta, aStop = 1 - F.beta_a;
    let g = "";
    for (const v of [1, .8, .6, .4]) g += line(L, Y(v), W - R, Y(v), "currentColor", 1, "", .15) + text(L - 7, Y(v) + 4, pct(v), "end", "m");
    g += text((L + W - R) / 2, H - 6, "the fight, from zero hour onward →", "middle", "m") + text(L, H - 22, "start", "start", "m");
    g += line(L, Y(dBreak), W - R, Y(dBreak), "var(--kd)", 1.5, "6 4") + text(W - R + 6, Y(dBreak) + 4, "defenders break", "start", "", "var(--kd)");
    g += line(L, Y(aStop), W - R, Y(aStop), "var(--ka)", 1.5, "6 4") + text(W - R + 6, Y(aStop) + (Math.abs(Y(aStop) - Y(dBreak)) < 14 ? (aStop > dBreak ? -8 : 16) : 4), "attack stops", "start", "", "var(--ka)");
    let br = 0; const n = 400;
    for (let i = 0; i < n; i++) {
      const t = trace(p, x, DRAWS[i]); br += t.end === "break";
      if (i < 22) g += poly(t.pts.map(q => [X(q[0]), Y(Math.max(q[2], .4))]), "var(--kd)", 1, "", .22) + poly(t.pts.map(q => [X(q[0]), Y(Math.max(q[1], .4))]), "var(--ka)", 1, "", .22);
    }
    g += poly(mid.pts.map(q => [X(q[0]), Y(Math.max(q[2], .4))]), "var(--kd)", 3.2) + poly(mid.pts.map(q => [X(q[0]), Y(Math.max(q[1], .4))]), "var(--ka)", 3.2);
    const e = mid.pts[mid.pts.length - 1];
    if (mid.end !== "none") g += `<circle cx="${X(e[0])}" cy="${Y(mid.end === "break" ? Math.max(e[2], .4) : e[1])}" r="7" fill="none" stroke="currentColor" stroke-width="2"/>`;
    g += text(L + 8, Y(.455), "defenders (D)", "start", "", "var(--kd)") + text(L + 120, Y(.455), "attackers (A)", "start", "", "var(--ka)");
    const pb = pBreak(p, x, 3000);
    const cap = `<b>${mid.end === "break" ? "In a typical run the defenders break first." : mid.end === "stop" ? "In a typical run the attack stops first." : "In a typical run neither side gives way."}</b> Each side loses men in proportion to the other's strength. The heavy lines are the typical run and the faint lines are others with different luck. Across 3,000 runs the line breaks in ${pct(pb)}.`;
    return [frame(W, H, g, "The fight: strength remaining on each side"), cap];
  },
  // How far the attack gets, against the objective and against what happened.
  outcome() {
    const p = P(), x = inputs(), r = stats(p, x, 3000), c = rowOf(), obs = c ? c.observed.depth_km : null;
    const W = 560, H = 200, L = 16, R = 16, T = 30, B = 40, max = Math.max(3, x.od * 1.2, (obs || 0) * 1.2, r.d90 * 1.15), bins = 28, cnt = new Array(bins).fill(0);
    for (const d of r.ds) cnt[Math.min(bins - 1, Math.floor(d / max * bins))]++;
    const top = Math.max(...cnt), X = v => L + (W - L - R) * Math.min(v, max) / max, bw = (W - L - R) / bins;
    let g = "";
    cnt.forEach((k, i) => { const h = (H - T - B) * k / top; g += `<rect x="${L + i * bw + 1}" y="${H - B - h}" width="${bw - 2}" height="${h}" fill="var(--ka)" opacity=".8"/>`; });
    g += line(L, H - B, W - R, H - B, "currentColor", 1.5);
    const step = max > 12 ? 4 : max > 6 ? 2 : 1;
    for (let v = 0; v <= max; v += step) g += text(X(v), H - 22, v, "middle", "m");
    g += text((L + W - R) / 2, H - 4, "kilometres advanced (d)", "middle", "m");
    g += line(X(x.od), T - 6, X(x.od), H - B, "var(--ko)", 2, "3 4") + text(X(x.od) + (x.od > max * .7 ? -6 : 6), T - 10, `objective, ${x.od.toFixed(1)} km`, x.od > max * .7 ? "end" : "start", "", "var(--ko)");
    if (obs != null) g += `<path d="M${X(obs)},${H - B - 1} l-7,-14 h14z" fill="currentColor" stroke="var(--bg,#fff)" stroke-width="1.5"/>`;
    const cap = c ? `<b>Model: the line breaks in ${pct(r.pb)} of runs, with a typical advance of ${r.d50.toFixed(1)} km. History: the line ${c.observed.broke ? "broke" : "held"}, and the advance was ${obs.toFixed(2)} km</b> (black marker, measured on the map). The bars show how far the simulated attacks got.`
      : `<b>The line breaks in ${pct(r.pb)} of runs, with a typical advance of ${r.d50.toFixed(1)} km.</b> The bars show how far the simulated attacks got. A break carries the attack forward until the defender's reserves close the gap. The advance is capped at the objective, and the model then adds some scatter, because depth is only roughly known.`;
    return [frame(W, H, g, "Distance advanced in simulated runs"), cap];
  },
  // The result in one picture: the advantage against time under the two fits, with the half-way point of each.
  window() {
    const R0 = M.reference, ref = { novel: 1, tau: 0, warning: R0.warning, counter: R0.counter, fr: R0.force_ratio, reserves: R0.reserves, od: R0.objective_depth_km };
    const ts = [0, .25, .5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24], n = 2000;
    const ex = k => { const p = M.fits[k], base = pBreak(p, { ...ref, novel: 0 }, n); return ts.map(t => Math.max(0, pBreak(p, { ...ref, tau: t }, n) - base)); };
    const a = ex("fixed"), b = ex("fitted"), top = Math.max(a[0], b[0], .1) * 1.12;
    const W = 600, H = 290, L = 50, R = 18, T = 16, B = 44, X = t => L + (W - L - R) * t / 24, Y = v => T + (H - T - B) * (1 - v / top);
    let g = "";
    for (const v of [0, .25, .5, .75].filter(v => v < top)) g += line(L, Y(v), W - R, Y(v), "currentColor", 1, "", .16) + text(L - 7, Y(v) + 4, "+" + pct(v), "end", "m");
    for (const t of [0, 6, 12, 18, 24]) g += text(X(t), H - 24, t, "middle", "m");
    g += text((L + W - R) / 2, H - 5, "months since the method was first used", "middle", "m");
    g += poly(ts.map((t, i) => [X(t), Y(b[i])]), "currentColor", 2.5, "7 5") + poly(ts.map((t, i) => [X(t), Y(a[i])]), "var(--ka)", 3.2);
    const w = M.fits.fixed_window_months, hx = X(w), hy = Y(a[0] / 2);
    g += line(L, hy, hx, hy, "var(--ka)", 1, "3 3") + line(hx, hy, hx, Y(0), "var(--ka)", 1, "3 3") + `<circle cx="${hx}" cy="${hy}" r="6.5" fill="var(--ka)" stroke="currentColor" stroke-width="1.5"/>`;
    g += text(hx + 12, hy - 8, `halved after ${w.toFixed(1)} months`, "start", "", "var(--ka)");
    g += text(W - R, Y(b[b.length - 1]) + 22, "not halved after 24 months", "end");
    g += text(L + 6, Y(a[0] / 2) + 18, "half", "start", "m");
    const cap = `<b>Both lines fit the 18 records. They disagree about the answer.</b> Each shows how much a new method adds to the chance of a break, for the same reference attack. Red, solid: the countermeasure effect is fixed in advance. Black, dashed: it is fitted from the records.`;
    return [frame(W, H, g, "The method's added chance of a break against months since first use, under the two fits"), cap];
  },
};

// Every letter in plain words: what is read from the history, what is fitted, what is fixed in advance.
function params(el) {
  const A = M.fits.fixed, B = M.fits.fitted, half = p => (Math.log(2) / p.lam).toFixed(0), sb = (s, k) => `${s}<sub>${k}</sub>`;
  const row = (sym, cls, name, what, val) => `<div class="tp"><b class="${cls}">${sym}</b><div><strong>${name}.</strong> ${what}</div><div class="v">${val}</div></div>`;
  const two = (a, b) => `<span><i>Fixed version</i> ${a}</span><span><i>Fitted version</i> ${b}</span>`;
  const brk = p => pct(F.beta0 * (1 - p.psi));
  el.classList.add("tpar");
  el.innerHTML = `<h3>Every letter, in plain words</h3>
  <p class="tpn"><b>1. Read from the history, one set per attack.</b> These describe the situation. Nothing here is estimated.</p>`
    + row("n", "kn", "New method", "Was a new method used?", "yes or no")
    + row("τ", "kn", "Months since first use", "How long the enemy has had to learn about the method.", "0 at first use")
    + row("w", "kn", "Warning", "Did the defenders know it was coming?", "0 (none) to 3 (believed and acted on)")
    + row("c", "kn", "Countermeasures", "Did they have protection, such as respirators?", "0 (none) to 3 (issued and trained)")
    + row("r", "ka", "Force ratio", "Attackers for every defender at the point of attack.", "2 means two to one")
    + row("ρ", "ka", "Reserves", "Fresh troops close enough to follow up a break.", "0 (none) to 3 (massed)")
    + row("L", "", "Objective", "How far the attack was ordered to go.", "kilometres")
    + `<p class="tpn"><b>2. Fitted to the 18 records: five numbers.</b> These are what the model learns. The two versions of the model give them different values.</p>`
    + row("λ", "kn", "Fading", "How fast the surprise wears off with time alone.", two(`half gone after ${half(A)} months`, `half gone after ${half(B)} months`))
    + row(sb("φ", 0), "kn", "Shock", "The share of defenders put out of action when a method is first used on an unwarned enemy.", two((A.phi0 * 100).toFixed(1) + "%", (B.phi0 * 100).toFixed(1) + "%"))
    + row("ψ", "kn", "Panic", `How much sooner the rest give way. Ordinarily they break after losing ${pct(F.beta0)}.`, two(`at first use they break after losing ${brk(A)}`, `at first use they break after losing ${brk(B)}`))
    + row(sb("κ", "w"), "kn", "Effect of warning", "How much of the method's effect a fully warned defender cancels.", two(pct(A.kappa_w), pct(B.kappa_w)))
    + row(sb("κ", "c"), "kn", "Effect of countermeasures", "How much full, trained protection cancels.", two(pct(A.kappa_c) + ", set in advance", pct(B.kappa_c) + ", learned from the records"))
    + `<p class="tpn">The last line is the whole difference between the two versions. Set that one number in advance and the surprise fades within months. Let the records choose it and warning and protection do nearly all the work, so time alone hardly matters. Both versions fit the 18 records.</p>
  <p class="tpn"><b>3. Fixed in advance, the same for every attack.</b> Eighteen records are too few to estimate these, so they are assumptions.</p>`
    + row("a, b", "", "Fighting power", "How hard each man hits. Defenders are in trenches.", `one defender counts for ${(F.b0 / F.a0).toFixed(0)} attackers`)
    + row(sb("β", 0), "kd", "Defenders' breaking point", "The losses at which an ordinary defence gives way.", pct(F.beta0) + " lost")
    + row(sb("β", "a"), "ka", "Attackers' limit", "The losses at which an attack is called off.", pct(F.beta_a) + " lost")
    + row(sb("d", "break"), "", "Ground won by a break", "The advance that comes with breaking the line.", F.d_break + " km")
    + row(sb("v", 0), "", "Follow-up", "Further ground gained after a break. It depends on the reserves.", `about ${F.v0} km more with massed reserves, none without`)
    + row(sb("d", "creep"), "", "Ground won without a break", "The most an attack gains when the line holds.", F.d_creep + " km")
    + row(sb("d", "zone"), "", "Depth of the defences", "An advance past this counts as exploited.", F.d_zone + " km")
    + row("luck", "", "Chance", "No two fights go alike, so each attack is run thousands of times with different luck.", `fighting power varies by about ${pct(F.sigma_ab)}`);
}

function render() {
  document.querySelectorAll("figure[data-fig]").forEach(f => {
    const fn = FIG[f.dataset.fig]; if (!fn) return;
    if (f.dataset.fig === "window" && f.dataset.done) return;
    const [svg, cap] = fn(); f.classList.add("tf"); f.dataset.done = "1";
    f.innerHTML = svg + `<figcaption>${cap}</figcaption>`;
  });
  document.querySelectorAll("[data-thread-controls]").forEach(syncControls);
}

function load(id) {
  const c = M.cases.find(c => c.id === id), R0 = M.reference;
  if (!c) Object.assign(S, { row: "", novel: 1, tau: 0, fr: R0.force_ratio, warning: 0, counter: 0, reserves: 1, od: R0.objective_depth_km });
  else { const f = c.features; Object.assign(S, { row: id, novel: f.method === "none" ? 0 : 1, tau: +f.months_since_first_use, fr: +f.force_ratio, warning: +f.warning, counter: +f.countermeasures, reserves: +f.reserves_in_reach, od: Math.max(.5, +f.objective_depth_km) }); }
}
const MAPS = { "nchap15-0310": 1, "ypres15-0422": 1, "artois15-0509": 1, "loos15-0925": 1 };
function syncControls(el) {
  el.querySelector("select").value = S.row;
  const t = el.querySelector("input[type=range]"); t.value = S.tau; t.disabled = !S.novel;
  el.querySelector("output").textContent = S.novel ? S.tau.toFixed(1) : "no new method";
  el.querySelectorAll(".seg button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.v === S.fit)));
  const c = rowOf(), up = el.dataset.threadControls || "", map = c && MAPS[c.id.slice(0, c.id.lastIndexOf("-"))] ? c.id.slice(0, c.id.lastIndexOf("-")) : null;
  el.querySelector(".links").innerHTML = (c ? `This record: force ratio ${(+c.features.force_ratio).toFixed(2)}, warning ${c.features.warning} of 3, countermeasures ${c.features.countermeasures} of 3, reserves ${c.features.reserves_in_reach} of 3, objective ${(+c.features.objective_depth_km).toFixed(1)} km. ` : "The reference attack: force ratio 1.5, no warning or countermeasures, reserves 1 of 3, objective 8 km. ")
    + (map ? `<a href="${up}${map}-map.html">See it on the map</a> · ` : "") + `<a href="${up}explorer/${c ? "?row=" + c.id : ""}">Change every setting in the explorer</a>`;
}
function buildControls(el) {
  el.classList.add("tctl");
  el.innerHTML = `<label>Attack shown<select><option value="">Reference attack</option>${M.cases.map(c => `<option value="${c.id}">${c.name}</option>`).join("")}</select></label>`
    + `<label><span>Months since first use: <output></output></span><input type="range" min="0" max="24" step="0.1" aria-label="Months since the method was first used"></label>`
    + `<label>Version of the model<span class="seg"><button type="button" data-v="fixed">Fixed</button><button type="button" data-v="fitted">Fitted</button></span></label>`
    + `<div class="key"><span class="kd"><i></i>defenders</span><span class="ka"><i></i>attackers</span><span class="kn"><i></i>the new method's novelty</span></div><div class="links"></div>`;
  el.querySelector("select").addEventListener("change", e => { load(e.target.value); render(); });
  el.querySelector("input").addEventListener("input", e => { S.tau = +e.target.value; render(); });
  el.querySelector(".seg").addEventListener("click", e => { const b = e.target.closest("button"); if (b) { S.fit = b.dataset.v; render(); } });
}

function start() {
  let id = ""; try { id = new URLSearchParams(location.search).get("row") || ""; } catch (e) {}
  load(id);
  document.querySelectorAll("[data-thread-controls]").forEach(buildControls);
  document.querySelectorAll("[data-params]").forEach(params);
  render();
}
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
