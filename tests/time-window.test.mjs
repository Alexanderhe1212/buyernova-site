import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync } from "node:fs";
import {
  asClock, makeWindow, nextWorkingDate, csv, validReceipt, validate, dateAt,
} from "../public/assets/time-window.mjs";

const convert=(date,buyer,exporter="Asia/Shanghai",a="08:30",b="17:30")=>makeWindow({date,buyer,exporter,a,b});

for (const [zone,winter,summer] of [
  ["America/New_York","21:30","20:30"],
  ["America/Los_Angeles","00:30","23:30"],
  ["Europe/London","16:30","15:30"],
  ["Europe/Berlin","15:30","14:30"],
  ["Australia/Sydney","05:30","06:30"],
  ["Asia/Dubai","12:30","12:30"],
  ["Asia/Riyadh","13:30","13:30"],
  ["Asia/Kolkata","11:00","11:00"],
  ["Asia/Kathmandu","10:45","10:45"],
]) test("local morning in "+zone,()=>{
  assert.equal(convert("2026-12-22",zone).start.clock,winter);
  assert.equal(convert("2027-07-05",zone).start.clock,summer);
});

test("spring clocks change on different weekends in London and New York",()=>{
  for (const [date,clock] of [["2027-03-12","13:30"],["2027-03-15","12:30"],["2027-03-29","13:30"]]){
    assert.equal(convert(date,"America/New_York","Europe/London").start.clock,clock);
  }
});
test("offset changes can affect the exporter alone",()=>{
  const r=convert("2027-03-14","Europe/London","America/New_York","06:00","08:00");
  assert.equal(r.start.clock,"01:00");
  assert.equal(r.end.clock,"04:00");
  assert.equal(r.changed,true);
  assert.equal(r.weekend,true);
});
test("local dates and both directions of the date line",()=>{
  const east=convert("2026-12-22","America/New_York");
  assert.equal(east.end.date,"2026-12-23");
  assert.equal(east.primeEnd.clock,"23:30");
  assert.equal(east.primeEnd.date,"2026-12-22");
  const west=convert("2026-12-22","Australia/Sydney","America/Los_Angeles","00:15","00:35");
  assert.equal(west.start.date,"2026-12-21");
  assert.equal(west.primeEnd.clock,west.end.clock);
  const far=convert("2027-01-01","Pacific/Pago_Pago","Pacific/Kiritimati","23:00","23:59");
  assert.equal(far.start.date,"2027-01-03");
  assert.equal(far.start.clock,"00:00");
});
test("ambiguous and skipped wall-clock times never silently move an event",()=>{
  for (const [d,time,what] of [["2027-03-14","02:15","gap"],["2027-11-07","01:15","fold"]]){
    assert.throws(()=>convert(d,"America/New_York","Asia/Shanghai",time,"04:30"),e=>e.code===what);
    assert.throws(()=>convert(d,"America/New_York","Asia/Shanghai","00:05",time),e=>e.code===what);
  }
  const cross=convert("2027-03-14","America/New_York","Asia/Shanghai","00:30","04:30");
  assert.equal(cross.changed,true);
  assert.equal(cross.primeEnd.clock,"15:30");
});
test("bad input clears results and cannot produce guessed offsets",()=>{
  for(const [date,a,b] of [
    ["2026-02-29","09:00","17:00"],["2026-02-30","08:00","09:00"],["2026-01-01","24:00","24:01"],
    ["2026-11-01","16:00","15:00"],["2026-11-01","16:00","16:00"],["2026-11-01","","16:00"],
    ["2026-11-01","09:00","09:65"],["2026-11-01","09:59:59","17:00"],["","08:00","17:00"]
  ])assert.throws(()=>validate(date,a,b));
  assert.throws(()=>convert("2026-12-21","Invalid/Guess"));
  assert.throws(()=>convert("2026-12-21","Asia/Tokyo","Invalid/Guess"));
  assert.throws(()=>convert("2026-12-21",""));
  assert.equal(convert("2028-02-29","Europe/London").start.clock,"16:30");
});
test("explicit weekday preview preserves a weekend warning and the selected date",()=>{
  const r=convert("2027-03-27","Europe/London");
  assert.equal(r.weekend,true);
  assert.equal(r.start.date,"2027-03-27");
  assert.equal(nextWorkingDate("2027-03-27"),"2027-03-29");
  assert.equal(nextWorkingDate("2027-03-28"),"2027-03-29");
  assert.equal(nextWorkingDate("2027-03-29"),"2027-03-29");
  assert.equal(nextWorkingDate("2027-12-31"),"2027-12-31");
  assert.equal(nextWorkingDate("2028-01-01"),"2028-01-03");
});
test("clock parsing is independent of the browser's default zone",()=>{
  const t=Date.UTC(2026,11,31,16,0);
  assert.equal(dateAt(t,"Asia/Shanghai"),"2027-01-01");
  assert.equal(asClock(t,"Asia/Shanghai").clock,"00:00");
  assert.equal(asClock(t,"Asia/Shanghai").offset,480);
});
test("CSV handles Unicode, quotes, commas, and spreadsheet formula markers",()=>{
  const v=csv([["国家","Days"],["=SUM(A1)"," +2"],['"Hi", London',"Sydney"]]);
  assert.equal(v,'\uFEFF"国家","Days"\r\n"\'=SUM(A1)","\' +2"\r\n"""Hi"", London","Sydney"\r\n');
});
test("a form is received only with a saved ticket and a successful response",()=>{
  const good={ok:true,saved:true,id:"BN-20261221-C0FFEE123456ABCD"};
  assert.equal(validReceipt(true,good),true);
  for(const o of [null,{}, {...good,saved:false},{...good,id:""},{...good,id:"wrong"},{...good,ok:false}]){
    assert.equal(validReceipt(true,o),false);
  }
  assert.equal(validReceipt(false,good),false);
});
test("release map and tool retain city choices on both versions",()=>{
  const get=name=>readFileSync(new URL("../dist/"+name,import.meta.url),"utf8");
  for (const prefix of ["","zh/"]){
    const text=get(prefix+"tools/send-time-window-planner.html");
    assert.equal(text,get(prefix+"tools/send-time-window-planner/index.html"));
    for(const name of ["bnSendPlanner","stDate","stExporterTz","stWinStart","stWinEnd","stLeadForm","stCsv","stScheduleBody"]){
      assert.equal(text.split('id="'+name+'"').length,2);
    }
    const zones=Array.from(text.matchAll(/class="st-region-cb"[^>]*value="([^"]+)"/g),m=>m[1]);
    assert.equal(new Set(zones).size,zones.length);
    assert.ok(zones.length>=66 && zones.includes("Asia/Riyadh") && zones.includes("Asia/Dubai"));
    assert.ok(zones.includes("America/Los_Angeles") && zones.includes("Australia/Perth"));
    assert.equal(zones.filter(x=>x==="Europe/London").length,1);
    for(const zone of zones) assert.match(convert("2027-04-06",zone).start.clock,/^\d\d:\d\d$/);
    assert.doesNotMatch(text,/3\/7\/14|100% local SQLite|UTC-5 \(DST/);
    assert.ok(text.includes("BN-F-0060") && text.includes("BN-F-0065"));
    assert.match(text,/\/assets\/time-window\.mjs\?v=[0-9a-f]{8,}/);
  }
});

test("the published time-zone examples follow the buyer's date",()=>{
  const row=convert("2026-12-22","America/New_York");
  assert.equal(row.start.date+" "+row.start.clock,"2026-12-22 21:30");
  assert.equal(row.end.date+" "+row.end.clock,"2026-12-23 06:30");
  for(const [date,clock] of [["2027-03-12","13:30"],["2027-03-15","12:30"],["2027-03-29","13:30"]]){
    const uk=convert(date,"America/New_York","Europe/London");
    assert.equal(uk.start.clock,clock);
    assert.equal(uk.start.date,date);
  }
});
