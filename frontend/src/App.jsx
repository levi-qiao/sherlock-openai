import React, { useState, useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Layout, Menu, Spin, message } from 'antd'
import { RobotOutlined, HomeOutlined } from '@ant-design/icons'
import AgentPage from './pages/AgentPage'
import { getAgents } from './services/api'

const { Header, Sider, Content } = Layout

function App() {
  const [agents, setAgents] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedAgent, setSelectedAgent] = useState(null)

  useEffect(() => {
    loadAgents()
  }, [])

  const loadAgents = async () => {
    try {
      setLoading(true)
      const data = await getAgents()
      setAgents(data)
      if (data.length > 0) {
        setSelectedAgent(data[0].id)
      }
    } catch (error) {
      message.error('加载 Agent 列表失败')
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  const menuItems = [
    {
      key: 'home',
      icon: <HomeOutlined />,
      label: '首页',
    },
    {
      type: 'divider',
    },
    ...agents.map(agent => ({
      key: agent.id,
      icon: <RobotOutlined />,
      label: agent.name,
    })),
  ]

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{
        background: '#001529',
        color: '#fff',
        fontSize: '20px',
        padding: '0 24px',
        display: 'flex',
        alignItems: 'center'
      }}>
        <RobotOutlined style={{ marginRight: 12, fontSize: 24 }} />
        Agent 平台
      </Header>
      <Layout>
        <Sider width={250} theme="light">
          {loading ? (
            <div style={{ textAlign: 'center', padding: 24 }}>
              <Spin />
            </div>
          ) : (
            <Menu
              mode="inline"
              selectedKeys={[selectedAgent]}
              items={menuItems}
              onClick={({ key }) => {
                if (key !== 'home') {
                  setSelectedAgent(key)
                }
              }}
            />
          )}
        </Sider>
        <Content style={{ padding: 24, background: '#f0f2f5' }}>
          <Routes>
            <Route path="/" element={
              selectedAgent ? <Navigate to={`/agent/${selectedAgent}`} replace /> : <div>加载中...</div>
            } />
            <Route path="/agent/:agentId" element={<AgentPage />} />
            <Route path="*" element={
              selectedAgent ? <Navigate to={`/agent/${selectedAgent}`} replace /> : <Navigate to="/" replace />
            } />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}

export default App
