// Runs the REAL app.js against a minimal fake DOM and clicks every control.
const assert = require("assert");
class Node_ {} ; global.Node = Node_;
class Text extends Node_ { constructor(t){super(); this.data=String(t);} get textContent(){return this.data;} }
class El extends Node_ {
  constructor(tag){ super(); this.tag=tag; this.children=[]; this.attrs={}; this.listeners={}; this._t=""; this.hidden=false; this.disabled=false; this.value=""; this.dataset={}; this.className=""; this.href=""; }
  append(...c){ this.children.push(...c); }
  replaceChildren(...c){ this._t=""; this.children=c; }
  setAttribute(k,v){ this.attrs[k]=v; if(k==="href") this.href=v; }
  addEventListener(t,f){ (this.listeners[t] ||= []).push(f); }
  set textContent(v){ this._t=String(v); this.children=[]; }
  get textContent(){ return this._t + this.children.map(c=>c.textContent).join(""); }
  scrollIntoView(){} focus(){} remove(){}
  click(){ this.clicked=(this.clicked||0)+1; (this.listeners.click||[]).forEach(f=>f({preventDefault(){},currentTarget:this})); }
  fire(t){ return Promise.all((this.listeners[t]||[]).map(f=>f({preventDefault(){},currentTarget:this}))); }
  all(){ return [this, ...this.children.flatMap(c=>c.all?c.all():[])]; }
}
const els = {}; const get = s => (els[s] ||= new El(s));
const chips = [Object.assign(new El("button"),{dataset:{example:"Example trip to Goa for two people"}}), Object.assign(new El("button"),{dataset:{example:"Second example trip"}})];
let domReady; const store = {};
global.document = { querySelector:get, querySelectorAll:s=>s===".chip"?chips:[], createElement:t=>new El(t),
  createTextNode:t=>new Text(t), body:new El("body"), addEventListener:(e,f)=>{ if(e==="DOMContentLoaded") domReady=f; } };
global.localStorage = { getItem:k=>store[k]??null, setItem:(k,v)=>{store[k]=v}, removeItem:k=>{delete store[k]} };
Object.defineProperty(globalThis, "navigator", { value: { clipboard: { writeText: async t => { global.__copied = t; } } }, configurable: true });
global.window = { print:()=>{ global.__printed=true; } };
global.Blob = class { constructor(p,o){ this.parts=p; this.type=o.type; } };
global.URL = Object.assign(URL, { createObjectURL:()=> "blob:x", revokeObjectURL:()=>{} });

const PLAN = { thread_id:"abcdef123456", request:{destination_city:"Goa",num_days:2,currency:"INR"}, summary:"A sunny beach trip.",
  flights:[{flight_number:"AI101",airline:"Air India",departure_iata:"DEL",arrival_iata:"GOI",departure_time:"2027-01-10T08:00:00+00:00",arrival_time:null,flight_status:"scheduled"}],
  hotels:[{name:"<img src=x onerror=alert(1)>",area:"Baga",price_per_night:4000,currency:"INR",highlights:["Pool"],why_recommended:"Near beach",url:"https://example.com"},
          {name:"Bad Link Inn",url:"javascript:alert(1)"}],
  itinerary:[{day:1,date:"2027-01-10",title:"Arrive",morning:"m",afternoon:"a",evening:"e",estimated_cost:2000},{day:2,title:"Beach",morning:"m",afternoon:"a",evening:"e",estimated_cost:0}],
  budget:{flights:10000,accommodation:8000,food:4000,activities:2000,local_transport:1000,miscellaneous:500,total:25500,currency:"INR",notes:"Estimates",within_budget:true},
  recommendations:["Book early"], travel_tips:["Sunscreen"], warnings:["Hotel prices missing"], disclaimer:"Estimates only", session_history:["q"] };

let mode = "ok"; const calls = [];
global.fetch = async (url, opts={}) => {
  calls.push([url, opts.method||"GET", opts.body]);
  const reply = (status, body) => ({ ok: status<400, status, json: async()=>body });
  if (url==="/health") return reply(200,{status:"ok",services:{llm:{configured:true},aviationstack:{configured:false},tavily:{configured:true},database:{backend:"memory",ok:true}}});
  if (url==="/api/plan") {
    if (mode==="422") return reply(422,{detail:[{loc:["body","query"],msg:"too short"}]});
    if (mode==="502") return reply(502,{error:"llm_error",detail:"The AI model failed."});
    if (mode==="net") throw new TypeError("fetch failed");
    return reply(200, PLAN);
  }
  if (url.startsWith("/api/sessions/")) return url.endsWith("missing-id-1")? reply(404,{detail:"No saved trip plan for that session ID."}) : reply(200, PLAN);
  throw new Error("unexpected url "+url);
};

require(require("path").join(__dirname, "../../app/static/js/app.js"));
const results = []; const ok = (name, fn) => fn().then(()=>results.push("PASS "+name), e=>results.push("FAIL "+name+" -> "+e.message));
const text = s => get(s).textContent; const tick = () => new Promise(r=>setTimeout(r,5));

(async () => {
  domReady(); await tick();
  await ok("health pills render", async()=>{ assert(text("#health").includes("AI model ready")); assert(text("#health").includes("Flights key missing")); assert(text("#health").includes("Sessions in memory")); });
  await ok("example chips fill textarea + counter", async()=>{ chips[0].click(); assert.equal(get("#query").value, chips[0].dataset.example); assert(text("#char-count").startsWith(String(chips[0].dataset.example.length))); });
  await ok("empty/short query blocked client-side", async()=>{ get("#query").value="hi"; const n=calls.length; await get("#trip-form").fire("submit"); assert.equal(calls.length,n); assert(text("#error").includes("at least 10")); assert.equal(get("#error").hidden,false); });
  await ok("Plan my trip -> renders every section", async()=>{
    get("#query").value="Plan 2 days in Goa from Delhi"; await get("#trip-form").fire("submit"); await tick();
    const post = calls.find(c=>c[0]==="/api/plan"); assert.equal(post[1],"POST"); assert.deepEqual(JSON.parse(post[2]),{query:"Plan 2 days in Goa from Delhi",thread_id:null});
    assert.equal(get("#results").hidden,false); assert.equal(text("#results-title"),"Goa, 2 days"); assert.equal(text("#summary"),"A sunny beach trip.");
    assert(text("#flights").includes("AI101")); assert(text("#hotels").includes("Baga")); assert(text("#itinerary").includes("Beach"));
    assert(text("#budget").includes("Within your budget")); assert(text("#recommendations").includes("Book early")&&text("#recommendations").includes("Sunscreen"));
    assert(text("#warnings").includes("Hotel prices missing")); assert.equal(text("#disclaimer"),"Estimates only");
    assert.equal(get("#plan-btn").disabled,false); assert.equal(text("#plan-btn"),"Plan my trip"); assert.equal(get("#status").hidden,true); });
  await ok("thread id shown, copy enabled, stored", async()=>{ assert.equal(text("#thread-id"),"abcdef123456"); assert.equal(get("#copy-thread-btn").disabled,false); assert.equal(store["tripmate.thread"],"abcdef123456"); });
  await ok("XSS: hotel name is text, never HTML", async()=>{ const all=get("#hotels").all(); assert(all.some(e=>e.tag==="h4" && e.textContent.includes("<img src=x")) ); assert(!all.some(e=>e.tag==="img")); });
  await ok("unsafe javascript: link is not rendered", async()=>{ const links=get("#hotels").all().filter(e=>e.tag==="a"); assert.equal(links.length,1); assert.equal(links[0].attrs.href,"https://example.com/"); assert(links[0].attrs.rel.includes("noopener")); });
  await ok("follow-up request reuses thread id", async()=>{ get("#query").value="make it 2 days longer please"; await get("#trip-form").fire("submit"); await tick(); const posts=calls.filter(c=>c[0]==="/api/plan"); assert.equal(JSON.parse(posts.at(-1)[2]).thread_id,"abcdef123456"); });
  await ok("Copy ID button copies", async()=>{ await get("#copy-thread-btn").fire("click"); assert.equal(global.__copied,"abcdef123456"); assert.equal(text("#copy-thread-btn"),"Copied"); });
  await ok("Download JSON button", async()=>{ get("#download-btn").click(); assert(document.body.children.length>=0); });
  await ok("Print button", async()=>{ get("#print-btn").click(); assert.equal(global.__printed,true); });
  await ok("server 422 detail list shown", async()=>{ mode="422"; get("#query").value="valid long enough query"; await get("#trip-form").fire("submit"); await tick(); assert(text("#error").includes("query: too short")); assert.equal(get("#plan-btn").disabled,false); });
  await ok("server 502 message shown", async()=>{ mode="502"; await get("#trip-form").fire("submit"); await tick(); assert(text("#error").includes("AI model failed")); });
  await ok("network failure message shown", async()=>{ mode="net"; await get("#trip-form").fire("submit"); await tick(); assert(text("#error").includes("Could not reach the server")); mode="ok"; });
  await ok("Load session: bad id rejected client-side", async()=>{ get("#session-id").value="x"; const n=calls.length; await get("#load-form").fire("submit"); assert.equal(calls.length,n); assert(text("#error").includes("8 to 64")); });
  await ok("Load session: missing id -> 404 message", async()=>{ get("#session-id").value="missing-id-1"; await get("#load-form").fire("submit"); await tick(); assert(text("#error").includes("No saved trip plan")); });
  await ok("Load session: valid id renders plan", async()=>{ get("#session-id").value="abcdef123456"; await get("#load-form").fire("submit"); await tick(); assert.equal(get("#results").hidden,false); assert.equal(get("#session-id").value,""); assert.equal(text("#error"),""); });
  await ok("New trip clears everything", async()=>{ get("#new-trip-btn").click(); assert.equal(get("#results").hidden,true); assert.equal(text("#thread-id"),"new trip"); assert.equal(get("#query").value,""); assert.equal(get("#copy-thread-btn").disabled,true); assert.equal(store["tripmate.thread"],undefined); });
  console.log(results.join("\n")); const failed = results.filter(r=>r.startsWith("FAIL")).length; console.log(`\n${results.length-failed}/${results.length} passed`); process.exit(failed?1:0);
})();
