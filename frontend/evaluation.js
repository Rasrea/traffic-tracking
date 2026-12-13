import {get} from './api.js'

const colors=['#315ad4','#be4f20','#8e45bc','#008279','#c12a65','#946200']
Vue.createApp({
  data:()=>({
    dataset:'inflow',day:'2014-12-04',report:null,error:'',revision:0,
    site:'0',metric:'mae',target:'08:30',visible:[],
    datasets:{inflow:'纽约出租车 · 区域流入',outflow:'纽约出租车 · 区域流出'}
  }),
  mounted(){
    const params=new URLSearchParams(location.search)
    if(params.has('day'))this.day=params.get('day')
    if(params.has('target'))this.target=params.get('target')
    this.refresh()
  },
  computed:{
    ranking(){
      // 已启动的旧版服务只返回未舍入的 RMSE，可用它还原 MSE。
      return this.report.results.map((r,i)=>({...r,mse:r.mse ?? r.rmse ** 2,color:colors[i%colors.length]}))
        .sort((a,b)=>a[this.metric]-b[this.metric])
    },
    lines(){
      return [{name:'观测',color:'#152c48',values:this.report.observations[this.site]},
        ...this.ranking.filter(r=>this.visible.includes(r.id))
          .map(r=>({...r,values:r.series[this.site]}))]
    },
    ceiling(){return Math.max(1,Math.ceil(Math.max(...this.lines.flatMap(l=>l.values))/2)*2)},
    ticks(){return this.report.times.map((time,i)=>({time,i}))
      .filter(({i})=>i%12===0 || i===47)}
  },
  methods:{
    navigationUrl(forecast){
      return '/navigation.html?'+new URLSearchParams({forecast,target:this.target,dataset:this.dataset,day:this.day})
    },
    x(i){return 54+600*i/(this.report.times.length-1)},
    y(value){return 230-200*value/this.ceiling},
    points(values){return values.map((v,i)=>this.x(i)+','+this.y(v)).join(' ')},
    async refresh(){
      const id=++this.revision
      this.report=null
      this.error=''
      try{
        const data=await get('/api/evaluate?'+new URLSearchParams({dataset:this.dataset,day:this.day}))
        if(id!==this.revision)return
        this.site=Object.keys(data.observations)[0]
        this.visible=data.results.map(r=>r.id)
        this.report=data
      }catch(e){if(id===this.revision)this.error=e.message}
    }
  }
}).mount('#app')
