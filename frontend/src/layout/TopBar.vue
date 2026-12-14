<script setup>
import { useRouter } from 'vue-router'
const pages = useRouter().options.routes.filter((page) => page.name)
const icons = {
  dashboard: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  traffic: 'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15 M15 6v15',
  evaluation: 'M3 3v18h18 M7 14l5-6 4 3 5-7',
  navigation: 'M3 10L21 3l-7 18-3-8z',
}
import { ref, watchEffect } from 'vue'
const motion = ref(!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches)
watchEffect(() => document.documentElement.classList.toggle('still', !motion.value))
</script>
<template>
  <header>
    <div class="rail">
      <RouterLink class="brand" to="/">
        <svg viewBox="0 0 32 32" aria-hidden="true">
          <rect
            x="1"
            y="1"
            width="30"
            height="30"
            rx="6"
            fill="#ffbf32"
            stroke="currentColor"
            stroke-width="2"
          />
          <path d="M6 24V8h5l10 10V8h5v16h-5L11 14v10Z" fill="currentColor" />
        </svg>
        行迹
      </RouterLink>
      <nav aria-label="主菜单">
        <RouterLink v-for="page in pages" :key="page.name" :to="page.path">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="icons[page.name]" /></svg>
          {{ page.meta.title }}
        </RouterLink>
      </nav>
      <button role="switch" :aria-checked="motion" @click="motion = !motion">
        动态效果
        <span></span>
      </button>
    </div>
  </header>
</template>
<style scoped>
header {
  background: var(--paper);
  border-bottom: 2px solid var(--ink);
}
.rail,
a,
nav,
button {
  display: flex;
  align-items: center;
}
.rail {
  max-width: 1240px;
  margin: auto;
  justify-content: space-between;
  padding: 0 32px;
}
a,
button {
  color: inherit;
  text-decoration: none;
  gap: 9px;
  font-weight: 650;
}
.brand {
  font-size: 24px;
  letter-spacing: 2px;
}
.brand svg {
  width: 36px;
  height: 36px;
}
svg {
  width: 18px;
  height: 18px;
  margin: 0;
  background: none;
  border-radius: 0;
}
nav svg {
  stroke: currentColor;
  fill: none;
  stroke-linejoin: round;
  stroke-linecap: round;
  stroke-width: 1.9;
}
nav a {
  position: relative;
  padding: 23px 20px;
}
nav a::after {
  content: '';
  position: absolute;
  inset: auto 14px 0;
  height: 5px;
  background: var(--gold);
  transform: scaleX(0);
  transition: transform 0.25s;
}
nav a:hover::after,
nav a[aria-current]::after {
  transform: scaleX(1);
}
nav a[aria-current] {
  background: #ffbf321a;
}
button {
  margin: 0;
  width: auto;
  font-size: 13px;
  background: none;
  padding: 5px;
}
span {
  width: 36px;
  height: 21px;
  background: #dadde3;
  border: 2px solid;
  border-radius: 15px;
  padding: 2px;
  transition: background 0.2s;
}
span::before {
  content: '';
  display: block;
  width: 13px;
  height: 13px;
  background: currentColor;
  border-radius: 50%;
  transition: transform 0.2s;
}
[aria-checked='true'] span {
  background: var(--gold);
}
[aria-checked='true'] span::before {
  transform: translateX(15px);
}
@media (max-width: 920px) {
  .rail {
    flex-wrap: wrap;
    padding: 12px 16px 0;
  }
  nav {
    order: 3;
    width: 100%;
    justify-content: space-evenly;
  }
  nav a {
    font-size: 13px;
    padding: 14px 3px;
  }
  nav a::after {
    inset: auto 0 0;
    height: 4px;
  }
}
@media (max-width: 525px) {
  nav svg {
    display: none;
  }
}
</style>
