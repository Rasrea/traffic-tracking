import RoadMap from './map.js'
import {get} from './api.js'
Vue.createApp({
  components:{RoadMap},
  data:()=>({
    map:null,route:null,error:'',revision:0,
    labels:{search:'路径算法',forecast:'预测算法',cost:'代价模型'},
    form:{start:'A',end:'G',alpha:50,search:'dijkstra',forecast:'weighted',cost:'blend'}
  }),
  async mounted(){
    try{this.map=await get('/api/map');await this.refresh()}
    catch(e){this.error=e.message}
  },
  watch:{form:{deep:true,handler:'refresh'}},
  methods:{
    swap(){const f=this.form; [f.start,f.end]=[f.end,f.start]},
    async refresh(){
      const id=++this.revision
      this.error=''
      const query=new URLSearchParams({...this.form,alpha:this.form.alpha/100})
      try{
        const route=await get('/api/route?'+query)
        if(id===this.revision) this.route=route
      }catch(e){
        if(id===this.revision){this.route=null;this.error=e.message}
      }
    }
  }
}).mount('#app')
