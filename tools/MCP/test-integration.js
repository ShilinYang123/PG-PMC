#!/usr/bin/env node

// MCP服务器集成测试脚本
// 测试mcp-knowledge-graph与其他MCP服务器的协作

const { spawn } = require('child_process');
const path = require('path');

// 测试配置
const testConfig = {
  knowledgeGraphPath: path.join(__dirname, 'servers', 'mcp-knowledge-graph', 'dist', 'index.js'),
  testTimeout: 10000
};

// 测试用例
const testCases = [
  {
    name: '测试mcp-knowledge-graph基本功能',
    requests: [
      {
        jsonrpc: '2.0',
        id: 1,
        method: 'tools/list'
      },
      {
        jsonrpc: '2.0',
        id: 2,
        method: 'tools/call',
        params: {
          name: 'aim_create_entities',
          arguments: {
            entities: [{
              name: '集成测试实体',
              entityType: 'test',
              observations: ['这是集成测试创建的实体']
            }]
          }
        }
      },
      {
        jsonrpc: '2.0',
        id: 3,
        method: 'tools/call',
        params: {
          name: 'aim_search_nodes',
          arguments: {
            query: '集成测试'
          }
        }
      }
    ]
  }
];

// 执行测试
async function runTests() {
  console.log('开始MCP服务器集成测试...');
  
  for (const testCase of testCases) {
    console.log(`\n执行测试: ${testCase.name}`);
    
    try {
      const results = await runTestCase(testCase);
      console.log('✅ 测试通过');
      results.forEach((result, index) => {
        console.log(`  请求 ${index + 1}: ${result.success ? '成功' : '失败'}`);
        if (!result.success) {
          console.log(`    错误: ${result.error}`);
        }
      });
    } catch (error) {
      console.log('❌ 测试失败:', error.message);
    }
  }
}

// 执行单个测试用例
function runTestCase(testCase) {
  return new Promise((resolve, reject) => {
    const child = spawn('node', [testConfig.knowledgeGraphPath], {
      stdio: ['pipe', 'pipe', 'pipe']
    });
    
    let output = '';
    const results = [];
    let requestIndex = 0;
    
    child.stdout.on('data', (data) => {
      output += data.toString();
      
      // 解析JSON响应
      const lines = output.split('\n');
      for (const line of lines) {
        if (line.trim() && line.includes('"jsonrpc"')) {
          try {
            const response = JSON.parse(line);
            if (response.id && response.id <= testCase.requests.length) {
              results.push({
                success: !response.error,
                response: response,
                error: response.error ? response.error.message : null
              });
            }
          } catch (e) {
            // 忽略解析错误
          }
        }
      }
      
      // 发送下一个请求
      if (requestIndex < testCase.requests.length && results.length === requestIndex) {
        const request = testCase.requests[requestIndex];
        child.stdin.write(JSON.stringify(request) + '\n');
        requestIndex++;
      }
      
      // 所有请求完成
      if (results.length === testCase.requests.length) {
        child.kill();
        resolve(results);
      }
    });
    
    child.stderr.on('data', (data) => {
      console.log('stderr:', data.toString());
    });
    
    child.on('error', (error) => {
      reject(error);
    });
    
    // 超时处理
    setTimeout(() => {
      child.kill();
      reject(new Error('测试超时'));
    }, testConfig.testTimeout);
    
    // 发送第一个请求
    if (testCase.requests.length > 0) {
      child.stdin.write(JSON.stringify(testCase.requests[0]) + '\n');
      requestIndex = 1;
    }
  });
}

// 运行测试
if (require.main === module) {
  runTests().catch(console.error);
}

module.exports = { runTests };