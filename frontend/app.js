import RoadMap from './map.js'
import {get} from './api.js'
Vue.createApp({
  components:{RoadMap},
  data:()=>({
    comparison:null,map:null,route:null,error:'',revision:0,
    labels:{search:'路径算法',forecast:'预测算法',cost:'代价模型'},
    form:{target:'08:30',start:'A',end:'G',alpha:50,search:'dijkstra',forecast:'weighted',cost:'blend'}
  }),
  async mounted(){
    try{
      this.map=await get('/api/map')
      const params=new URLSearchParams(location.search)
      const forecast=params.get('forecast'), target=params.get('target')
      if(Object.hasOwn(this.map.options.forecast,forecast)) this.form.forecast=forecast
      if(this.map.targets.includes(target)) this.form.target=target
      await this.$nextTick()
      if(!this.revision) await this.refresh()
    }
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
        const request=get('/api/route?'+query)
        query.delete('forecast')
        const [route,comparison]=await Promise.all([request,
          this.form.target==='08:30'?null:get('/api/compare?'+query)])
        if(id===this.revision){this.route=route;this.comparison=comparison}
      }catch(e){
        if(id===this.revision){this.route=null;this.error=e.message}
      }
    }
  }
}).mount('#app')
