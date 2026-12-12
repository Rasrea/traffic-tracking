export default {
  props: ['network','result'],
  computed: {
    nodes(){return this.network.nodes},
    lines(){
      return this.network.roads.map(e=>{
        const a=this.nodes[e.u], b=this.nodes[e.v]
        const info=this.result.details[e.id]
        return {...e, a,b,info,chosen:this.result.segments.includes(e.id),
          color:info.load>=1?'#e65d42':info.load>=.7?'#edaa32':'#0eaa83'}
      })
    }
  },
  template:`<svg viewBox="0 0 600 400" aria-label="道路连接与推荐路线">
    <g v-for="e in lines">
      <title>{{e.id}} · {{e.km}} km · 预测 {{e.info.flow}} 辆</title>
      <line :x1="e.a.x" :y1="e.a.y" :x2="e.b.x" :y2="e.b.y"
        :stroke="e.chosen?'#255ce3':'#cbd6e0'" :stroke-width="e.chosen?8:5"/>
      <g :transform="'translate('+(e.a.x+e.b.x)/2+' '+(e.a.y+e.b.y)/2+')'">
        <rect x="-24" y="-12" width="48" height="24" rx="9" fill="white"/>
        <circle cx="-14" r="4" :fill="e.color"/><text x="6" y="5">{{e.km}}</text>
      </g>
    </g>
    <g v-for="(n,id) in nodes" :transform="'translate('+n.x+' '+n.y+')'">
      <circle r="17" :fill="result.path.includes(id)?'#255ce3':'#344762'" stroke="white" stroke-width="3"/>
      <text y="5" fill="white">{{id}}</text><text :y="n.y<100?-27:37">{{n.name}}</text>
    </g>
  </svg>`
}
