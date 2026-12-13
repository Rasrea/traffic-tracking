import {get} from './api.js'

Vue.createApp({
  data:()=>({
    day:'2014-12-04',slot:17,metric:'inflow',selected:0,
    graph:null,error:'',revision:0
  }),
  computed:{
    clock(){return String(Math.floor(this.slot/2)).padStart(2,'0')+(this.slot%2?':30':':00')},
    byId(){return Object.fromEntries(this.graph.nodes.map(n=>[n.id,n]))},
    current(){return this.byId[this.selected]},
    neighbors(){
      return this.graph.edges.filter(pair=>pair.includes(this.selected))
        .flat().filter(id=>id!==this.selected)
    },
    peak(){return Math.max(1,...this.graph.nodes.map(n=>n[this.metric]))}
  },
  mounted(){
    const time=new URLSearchParams(location.search).get('time')
    if(/^2014-\d{2}-\d{2}T([01]\d|2[0-3]):(00|30):00Z$/.test(time)){
      this.day=time.slice(0,10)
      this.slot=Number(time.slice(11,13))*2+Number(time.slice(14,16))/30
    }
    this.refresh()
  },
  methods:{
    x(n){return 40+80*n.column_id},
    y(n){return 30+60*n.row_id},
    light(n){return 95-60*Math.sqrt(n[this.metric]/this.peak)},
    describe(n){return `区域 ${n.id}，流入 ${n.inflow}，流出 ${n.outflow}`},
    async refresh(){
      const version=++this.revision
      this.error=''
      try{
        const query=new URLSearchParams({time:this.day+'T'+this.clock+':00Z'})
        const graph=await get('/api/nyctaxi?'+query)
        if(version===this.revision) this.graph=graph
      }catch(e){
        if(version===this.revision){this.graph=null;this.error=e.message}
      }
    }
  }
}).mount('#app')
