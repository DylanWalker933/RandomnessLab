<script setup lang="ts">
import {onMounted} from 'vue'
import {LayoutDashboard,Database,Activity,ChartNoAxesCombined,History,FileText,BookOpen,Settings2,Languages,ShieldCheck,Plus,ArrowUpRight,FolderClock,X} from 'lucide-vue-next'
import {open} from '@tauri-apps/plugin-dialog'
import {ask,error,lang} from './api'
import {catalog,t,langs,init,page,ready,busy,last,keys} from './lab'
import './style.css'
const icons={home:LayoutDashboard,data:Database,run:Activity,analysis:ChartNoAxesCombined,history:History,report:FileText,guide:BookOpen,settings:Settings2}
const waves=Array.from({length:24},(_,j)=>Array.from({length:161},(_,i)=>`${i*3},${92+Math.sin(i/19+j/12)*45+Math.cos(i/14-j/11)*23+j*.8}`).join(' '))
async function quick(){
 const path=await open();if(!path)return
 busy.value=true
 try{await ask('start',{files:[{path,format:'auto'}],length:1000000,tests:['nist.frequency'],keep_tail:true,preview:false,alpha:0.01,workers:1})}catch(e){busy.value=false;throw e}
}
onMounted(init)
</script>
<template>
 <header><label class="row"><Languages :size="17"/><select v-model="lang"><option v-for="(l,i) in langs" :value="i">{{l}}</option></select></label><strong>{{t('app_title')}}</strong><code>v{{catalog.version}}</code></header>
 <div class="frame">
 <aside><div class="brand">Randomness<span>Lab</span></div>
 <template v-for="(icon,key) in icons"><small v-if="key==='home'||key==='guide'">{{t(key==='home'?'workspace':'resources')}}</small><button :class="{current:page===key}" @click="page=key"><component :is="icon" :size="18"/>{{t(key)}}<i v-if="key==='run'&&busy"/></button></template>
 <div class="engine"><b class="row"><i :class="{dim:!ready}"/>{{ready?t(busy?'status_testing':'ready'):'…'}}</b><div class="row"><ShieldCheck :size="15"/>{{t('offline')}}</div></div></aside>
 <main><div class="container">
 <div v-if="error" class="row alert">{{error}}<button @click="error=''" class="end"><X :size="16"/></button></div>
 <div class="row heading"><h1>{{t(page)}}</h1>
 <button class="primary end" v-if="page!=='run'" @click="page='run'"><Plus :size="17"/>{{t('new')}}</button></div>
 <template v-if="page==='home'">
 <section class="hero"><svg viewBox="0 0 480 200" preserveAspectRatio="none"><polyline v-for="(points,i) in waves" :points="points" fill="none" :stroke="i<14?'#3474ed':'#13aaa9'" stroke-width="1.2" opacity=".55"/></svg>
 <h2>{{t('intro')}}</h2><p>{{t('hint')}}</p><button class="primary" @click="page='run'">{{t('new')}} <ArrowUpRight :size="17"/></button></section>
 <div class="grid3"><button class="card family" v-for="(name,f) in catalog.standards" @click="page='guide'"><b>{{f==='gm'?'GM/T':String(f).toUpperCase()}}</b><span>{{name}}</span><small>{{keys(String(f)).length}} {{t('items')}}</small><ArrowUpRight :size="17"/></button></div>
 <section><h2>{{t('recent')}}</h2><div class="empty" v-if="!last"><FolderClock :size="34"/>{{t('empty')}}</div><p v-else>{{last[2].start}} · {{t(last[1])}} · {{last[2].completed}} {{t('sample')}}</p></section>
 </template>
 <section v-else-if="page==='run'"><h2>{{t('quick')}} · {{t('nist.frequency')}}</h2><button :disabled="!ready||busy" @click="quick">{{t(busy?'status_testing':'add_files')}}</button><pre v-if="last">{{JSON.stringify(last,null,2)}}</pre></section>
 <div class="grid3" v-else-if="page==='guide'"><section v-for="(name,f) in catalog.standards"><h2>{{name}}</h2><p v-for="k in keys(String(f))">{{t(k)}}</p></section></div>
 <section v-else-if="page==='settings'"><h2>{{t('language')}}</h2><div class="row"><button v-for="(l,i) in langs" :class="{primary:lang===i}" @click="lang=i">{{l}}</button></div></section>
 <section v-else>{{t('soon')}}</section>
 </div></main></div>
</template>
