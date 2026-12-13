import {get} from './api.js'
import RoadMap from './map.js'

Vue.createApp({
  components:{RoadMap},
  data:()=>({
    day:'2014-01-01',clock:'08:30',graph:null,error:'',revision:0,
    times:Array.from({length:48},(_,i)=>String(Math.floor(i/2)).padStart(2,'0')+(i%2?':30':':00')),
    ranking:[],reportError:'',map:null,route:null,routeError:''
  }),
  computed:{
    top(){
      const sum=n=>n.inflow+n.outflow
      return [...this.graph.nodes].sort((a,b)=>sum(b)-sum(a)).slice(0,8)
    },
    peak(){return Math.max(1,...this.top.flatMap(n=>[n.inflow,n.outflow]))}
  },
  mounted(){
    this.refresh()
    get('/api/evaluate?dataset=roads')
      .then(report=>{this.ranking=report.results.sort((a,b)=>a.mae-b.mae)})
      .catch(e=>{this.reportError=e.message})
    Promise.all([get('/api/map'),get('/api/route')])
      .then(([map,route])=>{this.map=map;this.route=route})
      .catch(e=>{this.routeError=e.message})
  },
  methods:{
    total(key){return this.graph.nodes.reduce((sum,n)=>sum+n[key],0).toLocaleString('zh-CN')},
    async refresh(){
      const id=++this.revision
      this.graph=null
      this.error=''
      if(!this.day){this.error='请选择 2014 年内的日期';return}
      try{
        const graph=await get('/api/nyctaxi?time='+this.day+'T'+this.clock+':00Z')
        if(id===this.revision)this.graph=graph
      }catch(e){if(id===this.revision)this.error=e.message}
    }
  }
}).mount('#app')
