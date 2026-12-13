export default {
  props:['network','result'],
  computed:{
    peak(){return Math.max(1,...Object.values(this.result.flows))},
    points(){return this.result.path.map(id=>this.point(id).join(',')).join(' ')}
  },
  methods:{
    point(id){
      const n=this.network.nodes[id]
      return [30+n.col*78,22+n.row*38]
    },
    fill(id){
      if(this.result.path.includes(id))return '#255ce3'
      return 'hsl(35 95% '+(96-38*Math.sqrt(this.result.flows[id]/this.peak))+'%)'
    }
  },
  template:`<svg viewBox="0 0 372 576" style="max-height:610px" aria-label="纽约 15 行 5 列区域预测与路线">
    <polyline v-for="pair in network.edges" :points="pair.map(id=>point(id).join(',')).join(' ')" stroke="#b4c5d6" stroke-width="2"/>
    <polyline :points="points" fill="none" stroke="#255ce3" stroke-width="6" stroke-linejoin="round"/>
    <g v-for="(n,id) in network.nodes" :key="id" :transform="'translate('+point(id).join(' ')+')'">
      <title>区域 {{id}} · 预测 {{result.flows[id]}} 辆</title>
      <rect x="-24" y="-14" width="48" height="28" rx="8" :fill="fill(id)"/>
      <text y="5" font-size="13" :fill="result.path.includes(id)?'white':'#192e45'">{{id===result.path[0]?'起 ':id===result.path.at(-1)?'终 ':''}}{{id}}</text>
    </g>
  </svg>`
}
