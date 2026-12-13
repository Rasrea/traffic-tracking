<script setup>
import { useRouter } from 'vue-router'
const pages = useRouter().options.routes.filter((page) => page.name)
const icons = {
  dashboard: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  traffic: 'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15 M15 6v15',
  evaluation: 'M3 3v18h18 M7 14l5-6 4 3 5-7',
  navigation: 'M3 10L21 3l-7 18-3-8z',
}
</script>
<template>
  <header>
    <RouterLink class="brand" to="/">
      <svg viewBox="0 0 36 36" aria-hidden="true">
        <rect width="36" height="36" rx="10" fill="#51e1c2" />
        <path
          d="M8 24L16 10L21 24L28 12"
          stroke="#112540"
          stroke-width="3.5"
          fill="none"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
      行迹
    </RouterLink>
    <small>智能交通实验室</small>
    <nav aria-label="主菜单">
      <RouterLink v-for="page in pages" :key="page.name" :to="page.path">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="icons[page.name]" /></svg>
        {{ page.meta.title }}
      </RouterLink>
    </nav>
  </header>
</template>
<style scoped>
header {
  position: fixed;
  inset: 0 auto 0 0;
  width: 212px;
  background: #112540;
  padding: 32px 16px;
  overflow: auto;
  z-index: 2;
}
header a {
  display: flex;
  align-items: center;
  gap: 12px;
  text-decoration: none;
  color: #c5d5ea;
  padding: 14px;
  border-radius: 10px;
}
header svg {
  margin: 0;
  width: 20px;
  height: 20px;
  background: none;
  border-radius: 0;
  flex: none;
}
header .brand {
  font-size: 23px;
  letter-spacing: 3px;
  font-weight: 700;
  color: white;
  padding: 0 12px;
}
.brand svg {
  width: 36px;
  height: 36px;
}
header small {
  color: #9fb5d0;
  margin: 10px 12px 32px;
  letter-spacing: 2px;
}
nav {
  display: grid;
  gap: 6px;
}
nav svg {
  stroke: currentColor;
  fill: none;
  stroke-linejoin: round;
  stroke-linecap: round;
  stroke-width: 1.7;
}
nav a:hover {
  background: #213853;
  color: white;
}
nav a[aria-current] {
  background: #21465b;
  color: #77f3d5;
  font-weight: 650;
}

@media (max-width: 1050px) {
  header {
    position: static;
    width: auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px;
  }
  header small {
    display: none;
  }
  nav {
    display: flex;
  }
  nav a {
    padding: 10px;
    gap: 6px;
  }
}
@media (max-width: 740px) {
  header {
    display: block;
    padding: 12px 6px 6px;
  }
  header .brand {
    font-size: 18px;
    margin-bottom: 10px;
    gap: 8px;
  }
  .brand svg {
    width: 26px;
    height: 26px;
  }
  nav {
    justify-content: space-evenly;
    gap: 0;
  }
  nav a {
    font-size: 13px;
    padding: 9px 4px;
  }
  nav svg {
    display: none;
  }
}
</style>
