import RoadMap from './map.js'
import {get} from './api.js'
Vue.createApp({
  components:{RoadMap},
  data:()=>({
    comparison:[],map:null,error:'',revision:0,forecast:'weighted',
    form:{day:'2014-12-04',dataset:'inflow',target:'08:30',start:'0',end:'74',alpha:50,search:'dijkstra'}
  }),
  computed:{
    route(){return this.comparison.find(r=>r.id===this.forecast)}
  },
  async mounted(){
    try{
      const params=new URLSearchParams(location.search)
      for(const key of ['day','dataset','target','start','end']){
        if(params.has(key))this.form[key]=params.get(key)
      }
      this.forecast=params.get('forecast')||'weighted'
      this.map=await get('/api/map')
      await this.refresh()
    }catch(e){this.error=e.message}
  },
  watch:{form:{deep:true,handler(){if(this.map)this.refresh()}}},
  methods:{
    swap(){const f=this.form; [f.start,f.end]=[f.end,f.start]},
    async refresh(){
      const id=++this.revision
      this.error=''
      this.comparison=[]
      const query=new URLSearchParams({...this.form,alpha:this.form.alpha/100})
      try{
        const rows=await get('/api/compare?'+query)
        if(id!==this.revision)return
        this.comparison=rows
        if(!this.route)this.forecast='weighted'
      }catch(e){if(id===this.revision)this.error=e.message}
    }
  }
}).mount('#app')
