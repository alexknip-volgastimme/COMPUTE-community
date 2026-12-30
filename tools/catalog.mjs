// SPDX-License-Identifier: GPL-3.0-only
// Only run inside the networkless builder. Read the upstream package and
// firmware using the same JS implementation as Sound Editor.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {execFileSync} from "node:child_process";
import {readFileSync as read, writeFileSync as write, mkdirSync, cpSync} from "node:fs";
import {join,resolve} from "node:path";
import {pathToFileURL} from "node:url";

const [sdk,input,site]=process.argv.slice(2).map(p=>resolve(p));
const upstream=path=>import(pathToFileURL(join(sdk,"web",path)));
const {defaultVersion}=await upstream("catalog.js");
const {describeModule}=await upstream("llfx-description.js");
const {moduleMemory,libraryName,categoryName,panelButton,isCommunityId}=await upstream("module-library.js");
const json=file=>JSON.parse(read(file));
const digest=bytes=>createHash("sha256").update(bytes).digest("hex");
const firmware=join(sdk,"web/firmware",defaultVersion);
const manifest=json(join(firmware,"manifest.json"));
const registry=json(join(input,"registry.json"));
const modules=[], root=join(site,"modules");
mkdirSync(root,{recursive:true});
for (const row of registry.entries) {
  if (row.status!=="active") continue;
  const dir=join(input,"effects",row.slug);
  const spec=json(join(dir,"module.json"));
  const file=row.slug+"-v"+row.version+".llfx", path=join(root,file);
  execFileSync("python3",[join(sdk,"sdk/llfx/build.py"),join(dir,"module.json"),join(dir,"effect.c"),path],
    {stdio:"inherit",timeout:60000});
  const project=new URL(spec.project);
  assert(project.protocol==="https:" && !project.username && !project.password);
  const bytes=read(path);
  const {id,version,developer,category,layout,name}=describeModule(bytes);
  const memory=moduleMemory(bytes);
  assert(isCommunityId(id) && id===Number(row.id) && version===row.version);
  assert.equal(name,spec.lcd_name ?? spec.name);
  assert.equal(developer,spec.developer);
  assert.equal(memory.stateBytes,spec.state_bytes);
  assert.equal(bytes.readUInt16LE(36),spec.latency_frames);
  assert(Math.ceil(memory.stateBytes/16)*16+memory.splitStateBytes<=0x3e000);
  assert.equal(bytes[6],spec.abi_minor);
  const abi=bytes[5]+"."+bytes[6];
  assert(/^1\.[456]$/.test(abi) && /^1\.\d+$/.test(manifest.llfxAbi) && bytes[6]<=Number(manifest.llfxAbi.slice(2)));
  for (const [profile,dma] of [["Legacy","minimal"],["Modern",16]]) {
    const pkg=manifest.packages.find(p=>p.profile===profile);
    const fw=join(firmware,pkg.file);
    assert.equal(digest(read(fw)),pkg.sha256);
    const capture=join("/tmp",row.slug+"-"+profile), scenario=capture+".json";
    write(scenario,JSON.stringify({dma,require_execution:[file]}));
    execFileSync(join(sdk,"tools/compumulator.sh"),["run","--mode","strict","--firmware",fw,
      "--module",path,"--scenario",scenario,"--out",capture],{stdio:"inherit",timeout:180000});
    const report=json(join(capture,"report.json"));
    assert(report.minimum_slack_us>0 && report.irqs>0 && !report.diagnostics.length);
  }
  modules.push({id,version,name:libraryName(spec.name),category:categoryName(category),
    panelButton:panelButton(category),origin:"Community",file,sha256:digest(bytes),...memory,
    abi,minFirmware:defaultVersion,uiVersion:layout?.editor ? 4 : layout?.version ?? 0,
    addedAt:row.addedAt,developer,description:spec.description,project:spec.project,
    license:spec.license,source:"../sources/"+row.slug+"/effect.c"});
  cpSync(dir,join(site,"sources",row.slug),{recursive:true});
}
cpSync(join(input,"LICENSE"),join(site,"LICENSE.txt"));
cpSync(join(input,"registry.json"),join(site,"registry.json"));
write(join(root,"catalog.json"),JSON.stringify({format:1,modules},null,2)+"\n");
console.log("Verified",modules.length,"Community effects against COMPUTE",defaultVersion);
