<script setup>
// Pixel coordinates keep the skyline and vehicles aligned on the same grid.
const blocks = [
  [0, 30, 36],
  [34, 42, 59],
  [76, 22, 41],
  [95, 36, 81],
  [134, 24, 55],
  [158, 27, 102],
  [190, 39, 68],
  [230, 26, 88],
  [255, 35, 46],
  [290, 26, 79],
  [320, 44, 58],
  [366, 30, 98],
  [396, 28, 72],
  [425, 30, 54],
  [455, 47, 85],
  [504, 32, 65],
  [540, 25, 46],
  [566, 31, 74],
  [600, 33, 106],
  [635, 30, 60],
  [665, 36, 80],
  [701, 24, 54],
]
</script>
<template>
  <svg
    class="scene"
    aria-hidden="true"
    viewBox="0 0 720 202"
    preserveAspectRatio="xMaxYMax slice"
    shape-rendering="crispEdges"
  >
    <defs>
      <pattern id="windows" width="7" height="9" patternUnits="userSpaceOnUse">
        <path fill="#d7edff" d="M1 0h3v5H1z" />
      </pattern>
      <pattern id="lanes" width="44" height="4" patternUnits="userSpaceOnUse">
        <path fill="#ffeec7" d="M0 0h25v3H0z" />
      </pattern>
      <g id="cloud" fill="#fffdf4">
        <path d="M0 16h9V9h10V4h9V0h22v5h7v7h14v4h9v5H0z" />
        <path fill="#dbe5fb" d="M7 21h65v3H7z" />
      </g>
      <g id="cab">
        <path fill="var(--ink)" d="M0 23V10h9l6-8h6V0h10v3h5l7 8h10v3h3v9z" />
        <path fill="currentColor" d="M2 20v-8h9l6-7h18l7 8h10v3h2v4z" />
        <path fill="#283552" d="M14 12l4-6h6v6zm13 0V6h7l5 6z" />
        <path fill="#fffcdd" d="M49 14h5v3h-5zM22 2h7v2h-7z" />
        <path fill="#f56338" d="M2 14h5v3H2z" />
        <path fill="var(--ink)" d="M18 14h3v2h3v-2h3v2h3v-2h3v2h-3v2h-3v-2h-3v2h-3v-2h-3z" />
        <g v-for="x in [11, 43]" :key="x" :transform="'translate(' + x + ' 21)'">
          <circle r="5" fill="var(--ink)" />
          <circle r="2" fill="#d1e4fa" />
        </g>
      </g>
    </defs>
    <circle cx="485" cy="79" r="53" fill="#ffbf38" />
    <path stroke="#ffdf82" stroke-width="4" d="M432 86h106m-104 10h102m-99 10h96" />
    <g class="clouds">
      <use href="#cloud" x="122" y="40" />
      <use href="#cloud" x="369" y="19" />
      <use href="#cloud" x="505" y="56" />
      <use href="#cloud" x="644" y="23" />
    </g>
    <path
      stroke="#273c65"
      stroke-width="2"
      fill="none"
      d="M211 30h4v3h4v-3h4m8-9h4v3h4v-3h4m316 9h4v3h4v-3h4"
    />
    <g
      v-for="([x, w, h], i) in blocks"
      :key="x"
      :transform="'translate(' + x + ' ' + (166 - h) + ')'"
    >
      <path
        :fill="['#9db8e8', '#809ad0', '#a6c9ef'][i % 3]"
        :d="'M0 0h5v-5h10v5H' + w + 'v' + h + 'H0Z'"
      />
      <rect x="3" y="4" :width="w - 7" :height="h - 4" fill="url(#windows)" />
      <rect :x="w - 6" width="6" :height="h" fill="#536fa5" />
    </g>
    <path fill="#273c65" d="M268 166V46h35V24h27v142Z" />
    <path fill="#6585bb" d="M271 166V49h28v117zm35 0V27h16v139z" />
    <rect x="273" y="52" width="23" height="90" fill="url(#windows)" />
    <path stroke="#ffe7ad" stroke-width="3" d="M310 31v85m7-85v85" />
    <g
      v-for="(h, i) in [30, 39, 50, 28, 70, 46, 55, 34, 53, 75, 42, 31, 36, 30, 25, 39, 50, 29, 45]"
      :key="i"
      :transform="'translate(' + i * 40 + ' ' + (166 - h) + ')'"
    >
      <path :fill="i % 2 ? '#334875' : '#445f97'" :d="'M0 0h39v' + h + 'H0Z'" />
      <rect x="4" y="5" width="30" :height="h - 5" fill="url(#windows)" />
      <path stroke="#ffd07a" stroke-width="4" d="M5 7h8m6 10h5m4 9h5" />
    </g>
    <!-- Suspension bridge -->
    <g fill="none" stroke="#192c4c">
      <path d="M335 148Q411 137 444 78Q520 185 619 47Q656 105 729 112" stroke-width="3" />
      <path
        v-for="x in 36"
        :key="x"
        :d="
          'M' +
          (360 + x * 10) +
          ' 151V' +
          (x < 9
            ? 145 - 0.008 * x * x * 100
            : x < 26
              ? 130 - 0.009 * (x * 10 - 160) ** 2
              : 50 + 1.16 * (x * 10 - 260) - 0.005 * (x * 10 - 260) ** 2)
        "
      />
      <path
        stroke-width="8"
        d="M437 161V72h14v89m-14-63h14m156 63V41h24v120m-24-87h24m-24 29h24M339 154l393-20"
      />
    </g>
    <path fill="#17243c" d="M0 166h720v36H0z" />
    <path fill="#405171" d="M0 170h720v29H0z" />
    <path fill="url(#lanes)" d="M0 191h720v3H0z" />
    <g
      class="drive"
      v-for="(delay, i) in [-5, -11, -15]"
      :key="i"
      :style="{ animationDelay: delay + 's', color: i === 1 ? '#ff7654' : '#ffc42e' }"
    >
      <use href="#cab" y="158" />
    </g>
  </svg>
</template>
<style scoped>
.scene {
  position: absolute;
  right: 0;
  bottom: 0;
  width: 64%;
  height: 100%;
  margin: 0;
  border-radius: 0;
  background: none;
  mask-image: linear-gradient(90deg, transparent, #000 19%);
}
.drive {
  animation: drive 18s linear infinite;
}

.clouds {
  animation: drift 14s ease-in-out infinite alternate;
}
@keyframes drive {
  from {
    transform: translateX(-60px);
  }
  to {
    transform: translateX(725px);
  }
}
@keyframes drift {
  to {
    transform: translateX(-55px);
  }
}
@media (max-width: 850px) {
  .scene {
    width: 100%;
    height: auto;
    mask-image: none;
  }
}
</style>
