import {ref,watch} from 'vue'
import {ask,connect,error,lang} from './api'
export const words:Record<string,string[]>={
 home:['工作台','Overview','Accueil'],data:['数据集管理','Datasets','Jeux de données'],run:['随机性检测','Testing','Tests'],analysis:['结果分析','Analysis','Analyse'],history:['历史记录','History','Historique'],report:['报告中心','Reports','Rapports'],guide:['标准说明','Standards','Normes'],settings:['系统设置','Settings','Préférences'],
 offline:['本地离线模式','Local processing','Traitement local'],ready:['引擎就绪','Engine ready','Moteur prêt'],
 new:['新建检测','New test','Nouveau test'],recent:['最近检测','Recent runs','Tests récents'],empty:['还没有检测记录','No runs yet','Aucun test enregistré'],
 intro:['从一组数据开始','Start with a dataset','Commencez par vos données'],
 hint:['导入本地文件，选择检测标准，查看统计结果。','Import local files, select tests and inspect the results.','Importez vos fichiers, choisissez les tests et analysez les résultats.'],
 quick:['快速检测','Quick test','Test rapide'],items:['检测项','tests','tests'],soon:['此模块尚在开发中','Under development','En développement'],
 workspace:['工作空间','Workspace','Espace de travail'],resources:['资源','Resources','Ressources'],
}
export const catalog=ref<{version:string,labels:Record<string,string[]>,standards:Record<string,string>,tests:Record<string,string[]>}>({version:'',labels:{},standards:{},tests:{}})
export const t=(k:string)=> (words[k]||catalog.value.labels[k]||catalog.value.tests[k])?.[lang.value]??k
export const langs=['简体中文','English','Français']
export const page=ref('home'),ready=ref(false),busy=ref(false),last=ref<any>(null)
export const keys=(f:string)=>Object.keys(catalog.value.tests).filter(k=>k.startsWith(f+'.'))
watch(lang,l=>{localStorage.setItem('language',String(l));document.documentElement.lang=['zh','en','fr'][l]},{immediate:true})
watch(page,()=>document.querySelector('main')?.scrollTo(0,0))
export async function init(){
 await connect((event,v)=>{
   if(event==='offline'){ready.value=false;busy.value=false;error.value='Engine offline'}
   if(event==='finish'){busy.value=false;last.value=v;if(v[1]==='error')error.value=v[2].error}
 })
 catalog.value=await ask('hello');ready.value=true
}
