import React, { useEffect, useRef, useState } from 'react'
import { Form, Input, InputNumber, Select, DatePicker, Upload, Button, message, Space, Alert, List, Typography } from 'antd'
import { UploadOutlined, SendOutlined, DownloadOutlined } from '@ant-design/icons'
import ReactMarkdown from 'react-markdown'
import { downloadFile, sendMessage, uploadFile } from '../services/api'

const { TextArea } = Input
const { RangePicker } = DatePicker
const { Text } = Typography

const FormInterface = ({ agentId, formConfig, sessionId, onSessionChange }) => {
  const [form] = Form.useForm()
  const [loading, setLoading] = useState(false)
  const [uploadedFiles, setUploadedFiles] = useState({})
  const [fileList, setFileList] = useState([])
  const [messages, setMessages] = useState([])
  const [followUp, setFollowUp] = useState('')
  const [activeSessionId, setActiveSessionId] = useState(sessionId)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  useEffect(() => {
    setActiveSessionId(sessionId)
  }, [sessionId])

  if (!formConfig || !formConfig.schema) {
    return <div>表单配置缺失</div>
  }

  const { schema, title, description } = formConfig

  const isEmptyValue = (value) => {
    if (value === null || value === undefined) return true
    if (typeof value === 'string') return value.trim() === ''
    if (Array.isArray(value)) return value.length === 0
    return false
  }

  const normalizeValues = (values) => {
    return Object.entries(values).reduce((acc, [key, value]) => {
      if (!isEmptyValue(value)) acc[key] = value
      return acc
    }, {})
  }

  const formatFieldValue = (value) => {
    if (Array.isArray(value)) {
      return value.map(item => formatFieldValue(item)).join(' 至 ')
    }

    if (value && typeof value === 'object') {
      if (typeof value.format === 'function') {
        return value.format('YYYY-MM-DD')
      }
      return JSON.stringify(value)
    }

    return String(value)
  }

  const inferResultType = (text) => {
    const responseText = (text || '').toLowerCase()
    const needsMoreInfoSignals = [
      '请告诉我',
      '请提供',
      '缺少',
      '信息不足',
      '不确定',
      '需要更多',
      'which fields',
      'need more information',
    ]
    const hasSignal = needsMoreInfoSignals.some(signal => responseText.includes(signal))
    return hasSignal ? 'warning' : 'success'
  }

  const buildFormContent = (values) => {
    return Object.entries(values)
      .map(([key, value]) => `${schema.properties[key]?.title || key}: ${formatFieldValue(value)}`)
      .join('\n')
  }

  const sendToAgent = async ({ requestMessage, displayMessage }) => {
    const userMessage = {
      role: 'user',
      content: displayMessage,
      timestamp: new Date().toISOString(),
    }

    setMessages(prev => [...prev, userMessage])
    setLoading(true)

    try {
      const response = await sendMessage({
        agent_id: agentId,
        session_id: activeSessionId,
        message: requestMessage,
        context: uploadedFiles,
      })

      if (response.session_id && response.session_id !== activeSessionId) {
        setActiveSessionId(response.session_id)
        onSessionChange?.(response.session_id)
      }

      const resultType = inferResultType(response.message)
      const assistantMessage = {
        role: 'assistant',
        content: response.message || '',
        files: response.files || [],
        type: resultType,
        timestamp: new Date().toISOString(),
      }

      setMessages(prev => [...prev, assistantMessage])
      message.success(resultType === 'warning' ? '已返回补充信息提示，可以继续回复' : '处理完成')
    } catch (error) {
      message.error(error.message)
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: `处理失败：${error.message}`,
          files: [],
          type: 'warning',
          timestamp: new Date().toISOString(),
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const handleUpload = (fieldName) => async (file) => {
    console.log('开始上传文件:', file.name, 'fieldName:', fieldName)
    try {
      const response = await uploadFile(file, agentId, activeSessionId)
      console.log('上传响应:', response)

      // 更新上传文件记录
      setUploadedFiles(prev => ({
        ...prev,
        [file.uid]: response.file_path,
      }))

      // 更新文件列表显示
      setFileList(prev => [...prev, {
        uid: file.uid,
        name: file.name,
        status: 'done',
        url: response.file_path,
      }])

      // 在任务描述中插入文件引用
      const taskDescField = 'task_description'
      const currentValue = form.getFieldValue(taskDescField) || ''
      const fileRef = `@[${file.name}]`
      const newValue = currentValue ? `${currentValue}\n${fileRef}` : fileRef

      console.log('当前任务描述值:', currentValue)
      console.log('新任务描述值:', newValue)

      form.setFieldValue(taskDescField, newValue)

      // 强制触发表单更新
      form.setFieldsValue({ [taskDescField]: newValue })

      message.success(`文件上传成功: ${file.name}`)
    } catch (error) {
      console.error('上传失败:', error)
      message.error('文件上传失败: ' + error.message)

      // 标记上传失败
      setFileList(prev => [...prev, {
        uid: file.uid,
        name: file.name,
        status: 'error',
      }])
    }
    return false
  }

  // 处理粘贴事件（支持粘贴图片）
  const handlePaste = async (e, fieldName) => {
    const items = e.clipboardData?.items
    if (!items) return

    for (let i = 0; i < items.length; i++) {
      const item = items[i]
      if (item.type.indexOf('image') !== -1) {
        e.preventDefault()
        const blob = item.getAsFile()
        if (blob) {
          // 生成文件名
          const timestamp = new Date().getTime()
          const ext = blob.type.split('/')[1] || 'png'
          const fileName = `pasted-image-${timestamp}.${ext}`
          const file = new File([blob], fileName, { type: blob.type })
          file.uid = `paste-${timestamp}`

          // 上传图片
          try {
            const response = await uploadFile(file, agentId, activeSessionId)

            // 更新文件列表
            setFileList(prev => [...prev, {
              uid: file.uid,
              name: fileName,
              status: 'done',
              url: response.file_path,
            }])

            setUploadedFiles(prev => ({
              ...prev,
              [file.uid]: response.file_path,
            }))

            // 在任务描述中插入图片引用
            const currentValue = form.getFieldValue(fieldName) || ''
            const imageRef = `@[${fileName}]`
            const newValue = currentValue ? `${currentValue}\n${imageRef}` : imageRef
            form.setFieldValue(fieldName, newValue)

            message.success('图片粘贴成功')
          } catch (error) {
            message.error('图片上传失败: ' + error.message)
          }
        }
      }
    }
  }

  const handleFollowUpPaste = async (e) => {
    const items = e.clipboardData?.items
    if (!items) return

    for (let i = 0; i < items.length; i++) {
      const item = items[i]
      if (item.type.indexOf('image') !== -1) {
        e.preventDefault()
        const blob = item.getAsFile()
        if (!blob) return

        const timestamp = new Date().getTime()
        const ext = blob.type.split('/')[1] || 'png'
        const fileName = `pasted-image-${timestamp}.${ext}`
        const file = new File([blob], fileName, { type: blob.type })
        file.uid = `paste-follow-up-${timestamp}`

        try {
          const response = await uploadFile(file, agentId, activeSessionId)

          setFileList(prev => [...prev, {
            uid: file.uid,
            name: fileName,
            status: 'done',
            url: response.file_path,
          }])

          setUploadedFiles(prev => ({
            ...prev,
            [file.uid]: response.file_path,
          }))

          const imageRef = `@[${fileName}]`
          setFollowUp(prev => prev ? `${prev}\n${imageRef}` : imageRef)
          message.success('图片粘贴成功')
        } catch (error) {
          message.error('图片上传失败: ' + error.message)
        }
      }
    }
  }

  const renderField = (fieldName, fieldSchema) => {
    const { type, title, description, enum: enumValues, format } = fieldSchema

    // 文件上传 - 不受 Form.Item 的 value 控制
    if (format === 'file' || type === 'file') {
      return null // 文件上传单独渲染，不在 Form.Item 内
    }

    // 日期范围
    if (format === 'date-range') {
      return <RangePicker style={{ width: '100%' }} />
    }

    // 日期
    if (format === 'date') {
      return <DatePicker style={{ width: '100%' }} />
    }

    // 枚举选择
    if (enumValues) {
      return (
        <Select>
          {enumValues.map(value => (
            <Select.Option key={value} value={value}>
              {value}
            </Select.Option>
          ))}
        </Select>
      )
    }

    // 数字
    if (type === 'number' || type === 'integer') {
      return <InputNumber style={{ width: '100%' }} />
    }

    // 多行文本
    if (format === 'textarea') {
      return (
        <TextArea
          rows={4}
          onPaste={(e) => handlePaste(e, fieldName)}
          placeholder="支持粘贴图片，上传文件后会自动插入 @[文件名] 引用"
        />
      )
    }

    // 默认文本
    return <Input />
  }

  const handleSubmit = async (values) => {
    const normalizedValues = normalizeValues(values)
    const formContent = buildFormContent(normalizedValues)

    // 构建消息
    const requestMessage = `${title || '表单提交'}\n` +
      `任务：请根据我提供的信息直接完成处理并给出结果。如果缺少关键信息，请先追问，我会继续补充。\n\n` +
      `已提供信息：\n${formContent}`

    await sendToAgent({
      requestMessage,
      displayMessage: `已提交表单信息：\n${formContent}`,
    })
  }

  const handleFollowUp = async () => {
    const content = followUp.trim()
    if (!content) return

    setFollowUp('')
    await sendToAgent({
      requestMessage: content,
      displayMessage: content,
    })
  }

  return (
    <div>
      {title && <h3>{title}</h3>}
      {description && <p style={{ color: '#666', marginBottom: 24 }}>{description}</p>}

      <Form
        form={form}
        layout="vertical"
        onFinish={handleSubmit}
      >
        {Object.entries(schema.properties || {}).map(([fieldName, fieldSchema]) => {
          // 文件上传字段单独渲染，不包裹在 Form.Item 中
          if (fieldSchema.format === 'file' || fieldSchema.type === 'file') {
            return (
              <div key={fieldName} style={{ marginBottom: 24 }}>
                <div style={{ marginBottom: 8 }}>
                  <label style={{ fontWeight: 500 }}>
                    {fieldSchema.title || fieldName}
                    {schema.required?.includes(fieldName) && <span style={{ color: 'red' }}> *</span>}
                  </label>
                </div>
                {fieldSchema.description && (
                  <div style={{ color: '#666', fontSize: 12, marginBottom: 8 }}>
                    {fieldSchema.description}
                  </div>
                )}
                <Upload
                  beforeUpload={handleUpload(fieldName)}
                  fileList={fileList}
                  onRemove={(file) => {
                    setFileList(prev => prev.filter(f => f.uid !== file.uid))
                    setUploadedFiles(prev => {
                      const newFiles = { ...prev }
                      delete newFiles[file.uid]
                      return newFiles
                    })
                  }}
                >
                  <Button icon={<UploadOutlined />}>选择文件</Button>
                </Upload>
              </div>
            )
          }

          // 其他字段正常渲染
          return (
            <Form.Item
              key={fieldName}
              name={fieldName}
              label={fieldSchema.title || fieldName}
              rules={[
                {
                  required: schema.required?.includes(fieldName),
                  message: `请输入${fieldSchema.title || fieldName}`,
                },
              ]}
              extra={fieldSchema.description}
            >
              {renderField(fieldName, fieldSchema)}
            </Form.Item>
          )
        })}

        <Form.Item>
          <Space>
            <Button type="primary" htmlType="submit" icon={<SendOutlined />} loading={loading}>
              {loading ? '处理中...' : '提交'}
            </Button>
            <Button onClick={() => form.resetFields()}>
              重置
            </Button>
          </Space>
        </Form.Item>
      </Form>

      {loading && (
        <Alert
          style={{ marginTop: 16 }}
          type="info"
          showIcon
          message="正在处理文件"
          description="大文件转换可能需要一些时间。后台日志会显示模型调用和工具调用进度，请不要重复提交。"
        />
      )}

      {messages.length > 0 && (
        <div style={{ marginTop: 16 }}>
          <Alert
            type="info"
            showIcon
            message="可以继续补充信息"
            description="如果处理结果里有追问，直接在下方输入补充内容继续发送；如果已生成文件，会在对应回复下显示下载按钮。"
          />

          <div style={{
            maxHeight: 420,
            overflowY: 'auto',
            padding: 16,
            background: '#fafafa',
            marginTop: 16,
            borderRadius: 8,
          }}>
            <List
              dataSource={messages}
              renderItem={(item) => (
                <div style={{
                  marginBottom: 16,
                  display: 'flex',
                  justifyContent: item.role === 'user' ? 'flex-end' : 'flex-start',
                }}>
                  <div style={{
                    maxWidth: '78%',
                    padding: 12,
                    borderRadius: 8,
                    background: item.role === 'user' ? '#1890ff' : '#fff',
                    color: item.role === 'user' ? '#fff' : '#000',
                    border: item.role === 'assistant' && item.type === 'warning' ? '1px solid #faad14' : undefined,
                  }}>
                    <ReactMarkdown>{item.content}</ReactMarkdown>
                    {item.files && item.files.length > 0 && (
                      <div style={{ marginTop: 8 }}>
                        <Text type="secondary">生成文件：</Text>
                        {item.files.map((file, idx) => (
                          <Button
                            key={`${file}-${idx}`}
                            type="link"
                            icon={<DownloadOutlined />}
                            href={downloadFile(file)}
                            target="_blank"
                            style={{ paddingLeft: 8 }}
                          >
                            {file}
                          </Button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}
            />
            <div ref={messagesEndRef} />
          </div>

          <Space.Compact style={{ width: '100%', marginTop: 16 }}>
            <TextArea
              value={followUp}
              onChange={(e) => setFollowUp(e.target.value)}
              onPaste={handleFollowUpPaste}
              onPressEnter={(e) => {
                if (!e.shiftKey) {
                  e.preventDefault()
                  handleFollowUp()
                }
              }}
              placeholder="继续补充信息...（Shift+Enter 换行，支持粘贴图片）"
              autoSize={{ minRows: 1, maxRows: 4 }}
              disabled={loading}
            />
            <Button
              type="primary"
              icon={<SendOutlined />}
              onClick={handleFollowUp}
              loading={loading}
            >
              继续发送
            </Button>
          </Space.Compact>
        </div>
      )}
    </div>
  )
}

export default FormInterface
