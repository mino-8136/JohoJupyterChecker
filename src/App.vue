<template>
  <v-app>
    <v-app-bar app color="primary" class="py-1">
      <v-app-bar-title>
        課題自動ジャッジシステム
        <div v-if="modeLabel" class="text-caption" data-testid="mode">
          <v-icon :icon="modeLabel.icon" size="small"></v-icon>
          {{ modeLabel.text }}
        </div>
      </v-app-bar-title>
      <template v-slot:append>
        <v-select
        class="mt-6 mr-3"
          label="コース選択"
          :items="allCourses"
          v-model="store.selectedCourse"
          variant="outlined"
        >
        </v-select>
      </template>
    </v-app-bar>
    <v-main>
      <v-alert v-if="loadError" type="warning" variant="tonal" class="ma-4">{{ loadError }}</v-alert>
      <AssignmentSelector ref="assignmentSelector"/>
      <AssignmentView />
    </v-main>
  </v-app>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import AssignmentSelector from './components/AssignmentSelector.vue'
import AssignmentView from './views/AssignmentView.vue'
import { useAssignmentStore } from '@/stores/assignmentStore'
import { apiFetch } from '@/components/utils/api'

const store = useAssignmentStore()
const allCourses = ref<string[]>([])
const assignmentSelector = ref<typeof AssignmentSelector>()
const loadError = ref('')
const mode = ref<'online' | 'offline' | ''>('')
const modeLabel = computed(() => {
  if (mode.value === 'offline') return { icon: 'mdi-folder', text: 'オフライン(docsフォルダの課題)' }
  if (mode.value === 'online') return { icon: 'mdi-web', text: 'オンライン(ネットの課題)' }
  return null
})

// オンラインとオフラインのどちらで動いているかを取得する
async function getMode() {
  try {
    const response = await apiFetch('/api/mode')
    if (response.ok) {
      mode.value = (await response.json()).mode
    }
  } catch (e) {
    console.error(e)
  }
}

// Pythonからコース一覧を取得し、jsonをstoreに設定する
async function getAllCourses() {
  try {
    const response = await apiFetch('/api/courses', {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!response.ok) {
      throw new Error('コースデータの取得に失敗しました')
    }

    const data = await response.json()
    store.allCoursesJSON = data.courses

    // App.vueからコース一覧を選べるように抽出する
    Object.keys(data.courses).forEach((course: string) => {
      allCourses.value.push(course)
    })

    console.log("Data Loaded")
  } catch (e) {
    console.error(e)
    loadError.value = '課題の一覧を取得できませんでした。'
    if (mode.value === 'online') {
      loadError.value += 'ネット接続を確認して、アプリを開き直してください。'
    }
  }
}

onMounted(async () => {
  // コース一覧の取得と初期コースの設定
  await getMode()
  await getAllCourses()
  if (loadError.value) return
  if (!allCourses.value.length) {
    loadError.value = '課題が見つかりません。docsフォルダの中に、課題を入れたフォルダを置いてください。'
    return
  }

  // 既定のコースがなければ(自作の課題だけの場合など)、最初のコースを選ぶ
  const defaultCourse = 'python_basic_101'
  const firstCourse = allCourses.value.includes(defaultCourse) ? defaultCourse : allCourses.value[0]
  if (store.selectedCourse === firstCourse) {
    assignmentSelector.value?.getAllAssignments(firstCourse)
  } else {
    store.selectedCourse = firstCourse // 変更を受けて、下の watch が課題を取得する
  }
})

watch(() => store.selectedCourse, async () => {
  // コースが変更されたら、そのコースの課題を取得
  if (assignmentSelector.value) {
    assignmentSelector.value.getAllAssignments(store.selectedCourse)
  }
})
</script>
