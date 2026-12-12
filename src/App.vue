<script setup lang="ts">
import {onMounted,ref} from 'vue'
import {connect,ask,error} from './api'
import {open} from '@tauri-apps/plugin-dialog'
const version=ref(''), message=ref(''),busy=ref(false)
onMounted(async()=>{
 try{
 await connect((event,value)=>{message.value=JSON.stringify({event,value},null,2);if(event==='finish')busy.value=false})
 version.value=(await ask('hello')).version
 }catch(e){error.value=String(e)}
})
async function run(){
 const path=await open();if(!path)return
 busy.value=true
 try{await ask('start',{files:[{path,format:'auto'}],length:1000000,tests:['nist.frequency'],keep_tail:true,preview:false,alpha:0.01,workers:1})}catch(e){busy.value=false;error.value=String(e)}
}
</script>
<template><h1>RandomnessLab {{version}}</h1><button :disabled="busy||!version" @click="run">导入文件并运行 NIST 频数检验</button><p>{{error}}</p><pre>{{message}}</pre></template>
