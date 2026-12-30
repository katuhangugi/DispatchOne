<template>
  <div class="auth-split-wrapper">
    <!-- 左侧企业级品牌视觉与运营效能指标 -->
    <div class="auth-banner-side">
      <!-- 官方标准红头卡车品牌标识 -->
      <div class="banner-logo-card">
        <img src="/assets/dispatchone_logo.png" alt="DispatchOne Intelligent Fleet Logistics" class="banner-logo-img" />
      </div>

      <div class="auth-banner-hero">
        <h2>智能调度与运力协同平台</h2>
        <p>
          面向物流快运与货运网络，提供运单接入、智能调度派工、司机协同作业及运费结算的一体化管理系统。
        </p>

        <div class="auth-stats-grid">
          <div class="auth-stat-box">
            <div class="auth-stat-title">全域接入</div>
            <div class="auth-stat-label">多渠道订单同步与预开单极速抓取</div>
          </div>
          <div class="auth-stat-box">
            <div class="auth-stat-title">规则派工</div>
            <div class="auth-stat-label">客户与地址双维度智能派车调度</div>
          </div>
          <div class="auth-stat-box">
            <div class="auth-stat-title">移动协同</div>
            <div class="auth-stat-label">司机端扫码提货与异常流转闭环</div>
          </div>
          <div class="auth-stat-box">
            <div class="auth-stat-title">结算中心</div>
            <div class="auth-stat-label">阶梯提成自动核算与经营报表分析</div>
          </div>
        </div>
      </div>

      <div class="auth-banner-footer">
        <span>© 2026 DispatchOne Logistics. All rights reserved.</span>
        <span>调度运营平台</span>
      </div>
    </div>

    <!-- 右侧表单操作区 -->
    <div class="auth-form-side">
      <div class="auth-card-panel">
        <!-- 顶部品牌 Logo -->
        <div class="form-logo-header">
          <img src="/assets/dispatchone_logo.png" alt="DispatchOne" class="form-logo-img" />
        </div>

        <!-- 登录标题与说明 -->
        <div class="auth-title-block">
          <h3 class="auth-form-heading">系统登录</h3>
          <p class="auth-form-subheading">请输入管理员账号和密码登录调度控制台</p>
        </div>

        <form @submit.prevent="handleSubmit">
          <div class="form-group">
            <label class="form-label">账号</label>
            <div class="input-wrapper">
              <svg class="input-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                <circle cx="12" cy="7" r="4"></circle>
              </svg>
              <input
                v-model="username"
                type="text"
                class="form-input"
                placeholder="请输入用户名"
                required
              />
            </div>
          </div>

          <div class="form-group">
            <label class="form-label">密码</label>
            <div class="input-wrapper">
              <svg class="input-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
              </svg>
              <input
                v-model="password"
                :type="showPassword ? 'text' : 'password'"
                class="form-input"
                placeholder="请输入密码"
                required
              />
            </div>
          </div>

          <div class="form-options-row">
            <label class="remember-label">
              <input type="checkbox" v-model="rememberMe" />
              <span>记住登录状态</span>
            </label>
            <button type="button" class="pwd-toggle-btn" @click="showPassword = !showPassword">
              {{ showPassword ? '隐藏密码' : '显示密码' }}
            </button>
          </div>

          <button type="submit" class="btn-submit" :disabled="authStore.loading">
            <span v-if="authStore.loading">正在登录...</span>
            <span v-else>登 录</span>
          </button>
        </form>

        <div class="auth-admin-note">
          <svg class="admin-note-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="16" x2="12" y2="12"></line>
            <line x1="12" y1="8" x2="12.01" y2="8"></line>
          </svg>
          <div class="admin-note-text">
            如需开通或重置账号，请联系系统超级管理员进行配置。
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const username = ref('')
const password = ref('')
const rememberMe = ref(true)
const showPassword = ref(false)

async function handleSubmit() {
  if (!username.value.trim() || !password.value) return
  const res = await authStore.login(username.value.trim(), password.value)
  if (res?.success) {
    router.push(res.redirect || authStore.userHomeRoute)
  }
}
</script>

<style scoped>
.auth-split-wrapper {
  display: grid;
  grid-template-columns: 1fr 1.1fr;
  min-height: calc(100vh - 30px);
  background: #ffffff;
}

/* 左侧品牌视觉栏 */
.auth-banner-side {
  background: #0b1329;
  border-right: 1px solid #1e293b;
  padding: 48px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  color: #f8fafc;
}

.banner-logo-card {
  background: #ffffff;
  border-radius: var(--radius-xl);
  padding: 14px 20px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
  display: flex;
  align-items: center;
  justify-content: center;
  max-width: 440px;
}

.banner-logo-img {
  width: 100%;
  height: auto;
  max-height: 80px;
  object-fit: contain;
  display: block;
}

.auth-banner-hero {
  margin: 30px 0;
}

.auth-banner-hero h2 {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.5px;
  line-height: 1.35;
  margin-bottom: 14px;
  color: #ffffff;
}

.auth-banner-hero p {
  font-size: 13.5px;
  line-height: 1.7;
  color: #94a3b8;
  margin-bottom: 28px;
}

.auth-stats-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.auth-stat-box {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: var(--radius-lg);
  padding: 16px;
}

.auth-stat-title {
  font-size: 14px;
  font-weight: 700;
  color: #38bdf8;
  margin-bottom: 4px;
}

.auth-stat-num {
  font-size: 22px;
  font-weight: 800;
  color: #60a5fa;
  font-family: 'JetBrains Mono', monospace;
  margin-bottom: 4px;
}

.auth-stat-label {
  font-size: 11.5px;
  color: #94a3b8;
  line-height: 1.4;
}

.auth-banner-footer {
  display: flex;
  justify-content: space-between;
  font-size: 11.5px;
  color: #64748b;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding-top: 20px;
}

/* 右侧表单操作区 */
.auth-form-side {
  background: var(--slate-100);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 24px;
}

.auth-card-panel {
  width: 100%;
  max-width: 440px;
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-xl);
  padding: 36px 32px;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -2px rgba(0, 0, 0, 0.05);
}

.form-logo-header {
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--slate-200);
  display: flex;
  align-items: center;
  justify-content: center;
}

.form-logo-img {
  height: 52px;
  width: auto;
  max-width: 100%;
  object-fit: contain;
  display: block;
}

/* 标题说明块 */
.auth-title-block {
  text-align: center;
  margin-bottom: 24px;
}

.auth-form-heading {
  font-size: 18px;
  font-weight: 700;
  color: var(--slate-900);
  margin-bottom: 6px;
}

.auth-form-subheading {
  font-size: 12px;
  color: var(--slate-500);
  line-height: 1.5;
}

.auth-admin-note {
  margin-top: 24px;
  padding: 12px 14px;
  background: var(--slate-50);
  border: 1px dashed var(--slate-300);
  border-radius: var(--radius-md);
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.admin-note-icon {
  width: 16px;
  height: 16px;
  color: var(--primary);
  flex-shrink: 0;
  margin-top: 2px;
}

.admin-note-text {
  font-size: 11.5px;
  color: var(--slate-600);
  line-height: 1.5;
}

/* 表单组 */
.form-group {
  margin-bottom: 18px;
}

.form-label {
  display: block;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--slate-700);
  margin-bottom: 6px;
}

.form-label-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.form-hint {
  font-size: 11px;
  color: var(--slate-500);
}

.input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.input-icon {
  position: absolute;
  left: 12px;
  width: 16px;
  height: 16px;
  color: var(--slate-400);
}

.form-input {
  width: 100%;
  height: 38px;
  padding: 0 12px 0 38px;
  font-size: 13px;
  border: 1px solid var(--slate-300);
  border-radius: var(--radius-md);
  background: #ffffff;
  color: var(--slate-800);
  transition: all 0.15s ease;
}

.form-input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.12);
  outline: none;
}

.form-options-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 22px;
  font-size: 12px;
  color: var(--slate-600);
}

.remember-label {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
}

.pwd-toggle-btn {
  color: var(--primary);
  font-weight: 500;
  font-size: 12px;
}

.btn-submit {
  width: 100%;
  height: 42px;
  background: var(--primary);
  color: #ffffff;
  border: none;
  border-radius: var(--radius-md);
  font-size: 14px;
  font-weight: 600;
  transition: background 0.15s ease;
}

.btn-submit:hover:not(:disabled) {
  background: var(--primary-hover);
}

.btn-submit:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

@media (max-width: 900px) {
  .auth-split-wrapper {
    grid-template-columns: 1fr;
  }
  .auth-banner-side {
    display: none;
  }
}
</style>
