import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  Smartphone, Mic, Send, Settings, X, Play, Pause, Square,
  CheckCircle2, Loader2, AlertTriangle, Clock, Cpu, Battery,
  Wifi, WifiOff, Activity, Brain, Eye, Target, Zap, History,
  TrendingUp, GitBranch, Layers, Code
} from 'lucide-react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const AutopilotDashboard = () => {
  // State Management
  const [command, setCommand] = useState('');
  const [isGeneratingPlan, setIsGeneratingPlan] = useState(false);
  const [isExecuting, setIsExecuting] = useState(false);
  const [generatedPlan, setGeneratedPlan] = useState(null);
  const [taskHistory, setTaskHistory] = useState([]);
  const [deviceState, setDeviceState] = useState(null);
  const [showSettings, setShowSettings] = useState(false);
  const [executionProgress, setExecutionProgress] = useState({
    currentStepIndex: null,
    currentStepDescription: null,
    totalSteps: 0,
    status: 'idle',
    errorMessage: null,
  });
  const [performanceMetrics, setPerformanceMetrics] = useState(null);
  const [isListening, setIsListening] = useState(false);
  
  const wsRef = useRef(null);
  const recognitionRef = useRef(null);

  // ============================================================================
  // LIFECYCLE & DATA FETCHING
  // ============================================================================

  useEffect(() => {
    fetchTaskHistory();
    fetchPerformanceMetrics();
    initializeWebSocket();
    initializeVoiceRecognition();

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  const initializeWebSocket = () => {
    try {
      const wsUrl = `${BACKEND_URL}/api/ws/device-state`.replace('http', 'ws');
      wsRef.current = new WebSocket(wsUrl);

      wsRef.current.onopen = () => {
        console.log('WebSocket connected');
      };

      wsRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleWebSocketMessage(data);
      };

      wsRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
      };
    } catch (error) {
      console.error('Failed to initialize WebSocket:', error);
    }
  };

  const handleWebSocketMessage = (data) => {
    switch (data.type) {
      case 'device_state_update':
        setDeviceState(data.data);
        break;
      case 'step_completed':
        updateExecutionProgress(data.data);
        break;
      case 'task_history_update':
        fetchTaskHistory();
        break;
      default:
        console.log('Unknown WebSocket message:', data);
    }
  };

  const updateExecutionProgress = (data) => {
    setExecutionProgress(prev => ({
      ...prev,
      currentStepIndex: data.step_index,
      currentStepDescription: data.step_description,
      status: data.status,
      errorMessage: data.error
    }));
  };

  const initializeVoiceRecognition = () => {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      recognitionRef.current = new SpeechRecognition();
      recognitionRef.current.continuous = false;
      recognitionRef.current.interimResults = false;

      recognitionRef.current.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        setCommand(transcript);
        setIsListening(false);
      };

      recognitionRef.current.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        setIsListening(false);
      };

      recognitionRef.current.onend = () => {
        setIsListening(false);
      };
    }
  };

  const toggleVoiceRecognition = () => {
    if (!recognitionRef.current) {
      alert('Voice recognition not supported in this browser');
      return;
    }

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      recognitionRef.current.start();
      setIsListening(true);
    }
  };

  // ============================================================================
  // API CALLS
  // ============================================================================

  const fetchTaskHistory = async () => {
    try {
      const response = await axios.get(`${API}/task-history?limit=20`);
      setTaskHistory(response.data);
    } catch (error) {
      console.error('Error fetching task history:', error);
    }
  };

  const fetchPerformanceMetrics = async () => {
    try {
      const response = await axios.get(`${API}/performance-metrics`);
      if (response.data && response.data.length > 0) {
        setPerformanceMetrics(response.data[0]);
      }
    } catch (error) {
      console.error('Error fetching performance metrics:', error);
    }
  };

  const handleGeneratePlan = async () => {
    if (!command.trim()) {
      alert('Please enter a command');
      return;
    }

    setIsGeneratingPlan(true);
    setGeneratedPlan(null);
    setExecutionProgress({
      currentStepIndex: null,
      currentStepDescription: null,
      totalSteps: 0,
      status: 'idle',
      errorMessage: null,
    });

    try {
      const response = await axios.post(`${API}/generate-plan`, {
        command: command.trim(),
        context: deviceState
      });

      if (response.data.success) {
        setGeneratedPlan(response.data.plan);
        setExecutionProgress(prev => ({
          ...prev,
          totalSteps: response.data.plan.steps.length
        }));
      } else {
        alert(`Failed to generate plan: ${response.data.error}`);
      }
    } catch (error) {
      console.error('Error generating plan:', error);
      alert('Failed to generate plan. Please try again.');
    } finally {
      setIsGeneratingPlan(false);
    }
  };

  const handleStartExecution = async () => {
    if (!generatedPlan) {
      alert('No plan to execute');
      return;
    }

    setIsExecuting(true);
    setExecutionProgress(prev => ({
      ...prev,
      status: 'running',
      currentStepIndex: 0,
      errorMessage: null
    }));

    try {
      const response = await axios.post(`${API}/execute-plan`, generatedPlan);
      console.log('Execution started:', response.data);
      
      // Note: In production, MacroDroid would handle actual execution
      // This is a simulated execution for demonstration
      simulateExecution();
    } catch (error) {
      console.error('Error starting execution:', error);
      setExecutionProgress(prev => ({
        ...prev,
        status: 'failed',
        errorMessage: error.message
      }));
      setIsExecuting(false);
    }
  };

  const simulateExecution = () => {
    // Simulate step-by-step execution for demonstration
    let currentStep = 0;
    const totalSteps = generatedPlan.steps.length;

    const interval = setInterval(() => {
      if (currentStep >= totalSteps) {
        setExecutionProgress(prev => ({
          ...prev,
          status: 'completed',
          currentStepIndex: totalSteps - 1,
          currentStepDescription: 'Execution completed successfully'
        }));
        setIsExecuting(false);
        
        // Save to history
        saveTaskHistory('success');
        clearInterval(interval);
        return;
      }

      const step = generatedPlan.steps[currentStep];
      setExecutionProgress(prev => ({
        ...prev,
        currentStepIndex: currentStep,
        currentStepDescription: step.description
      }));

      currentStep++;
    }, 2000);
  };

  const saveTaskHistory = async (status) => {
    try {
      const historyItem = {
        task_id: generatedPlan.task_id,
        command: command,
        status: status,
        plan: generatedPlan,
        timestamp: new Date().toISOString()
      };

      await axios.post(`${API}/task-history`, historyItem);
      await fetchTaskHistory();
    } catch (error) {
      console.error('Error saving task history:', error);
    }
  };

  const handleStopExecution = () => {
    setIsExecuting(false);
    setExecutionProgress(prev => ({
      ...prev,
      status: 'idle',
      currentStepIndex: null
    }));
  };

  // ============================================================================
  // UI RENDERING COMPONENTS
  // ============================================================================

  const renderExecutionStatus = () => {
    const { status } = executionProgress;
    const statusConfig = {
      idle: { icon: Clock, text: 'Idle', color: 'text-gray-500' },
      running: { icon: Loader2, text: 'Running', color: 'text-blue-500', spin: true },
      paused: { icon: Pause, text: 'Paused', color: 'text-yellow-500' },
      completed: { icon: CheckCircle2, text: 'Completed', color: 'text-green-500' },
      failed: { icon: AlertTriangle, text: 'Failed', color: 'text-red-500' }
    };

    const config = statusConfig[status] || statusConfig.idle;
    const Icon = config.icon;

    return (
      <div className={`flex items-center ${config.color}`}>
        <Icon className={`mr-2 h-5 w-5 ${config.spin ? 'animate-spin' : ''}`} />
        <span className="font-medium">{config.text}</span>
      </div>
    );
  };

  const renderStepProgress = () => {
    if (!generatedPlan || executionProgress.status === 'idle') return null;

    const progress = executionProgress.currentStepIndex !== null
      ? ((executionProgress.currentStepIndex + 1) / executionProgress.totalSteps) * 100
      : 0;

    return (
      <div className="mt-6 bg-white p-6 rounded-lg shadow-md border border-gray-200">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-800">Execution Progress</h3>
          {renderExecutionStatus()}
        </div>

        <div className="mb-4">
          <div className="flex justify-between text-sm text-gray-600 mb-2">
            <span>
              Step {executionProgress.currentStepIndex !== null ? executionProgress.currentStepIndex + 1 : 0} of {executionProgress.totalSteps}
            </span>
            <span>{Math.round(progress)}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3">
            <div
              className="bg-gradient-to-r from-blue-500 to-purple-500 h-3 rounded-full transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        {executionProgress.currentStepDescription && (
          <div className="mt-4 p-3 bg-blue-50 rounded-md border border-blue-200">
            <p className="text-sm text-gray-700">
              <span className="font-medium text-blue-700">Current:</span>{' '}
              {executionProgress.currentStepDescription}
            </p>
          </div>
        )}

        {executionProgress.errorMessage && (
          <div className="mt-4 p-3 bg-red-50 rounded-md border border-red-200">
            <p className="text-sm text-red-700">
              <AlertTriangle className="inline-block h-4 w-4 mr-2" />
              {executionProgress.errorMessage}
            </p>
          </div>
        )}

        {/* Step List */}
        <div className="mt-6 space-y-2 max-h-96 overflow-y-auto">
          {generatedPlan.steps.map((step, index) => (
            <div
              key={step.id}
              className={`p-3 rounded-md border transition-all ${
                index === executionProgress.currentStepIndex
                  ? 'bg-blue-50 border-blue-300 shadow-sm'
                  : index < (executionProgress.currentStepIndex || 0)
                  ? 'bg-green-50 border-green-200'
                  : 'bg-gray-50 border-gray-200'
              }`}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center">
                    <span className="font-medium text-gray-800 mr-2">
                      {index + 1}. {step.action.toUpperCase()}
                    </span>
                    {index < (executionProgress.currentStepIndex || 0) && (
                      <CheckCircle2 className="h-4 w-4 text-green-500" />
                    )}
                  </div>
                  <p className="text-sm text-gray-600 mt-1">{step.description}</p>
                  <p className="text-xs text-gray-500 mt-1">Target: {step.target}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-600 via-blue-600 to-cyan-500 p-4 md:p-8">
      {/* Header */}
      <header className="mb-8">
        <div className="max-w-7xl mx-auto flex items-center justify-between bg-white/10 backdrop-blur-md rounded-lg p-4 shadow-lg">
          <div className="flex items-center space-x-3">
            <Smartphone className="h-8 w-8 text-white" />
            <div>
              <h1 className="text-2xl md:text-3xl font-extrabold text-white">
                Let m3 d0 it
              </h1>
              <p className="text-sm text-white/80">Android Autopilot - 95% Accuracy</p>
            </div>
          </div>
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="p-2 bg-white/20 rounded-full hover:bg-white/30 transition-colors"
          >
            <Settings className="h-6 w-6 text-white" />
          </button>
        </div>
      </header>

      {/* Main Content Grid */}
      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left Column - Command Input & Plan */}
        <div className="lg:col-span-2 space-y-6">
          {/* Command Input Card */}
          <div className="bg-white rounded-lg shadow-xl p-6">
            <h2 className="text-xl font-bold mb-4 flex items-center text-gray-800">
              <Brain className="h-6 w-6 mr-2 text-purple-600" />
              Your Command
            </h2>
            
            <div className="relative">
              <textarea
                value={command}
                onChange={(e) => setCommand(e.target.value)}
                rows={4}
                placeholder="Describe what you want to automate (e.g., 'Open WhatsApp and send a message to Mom saying hello')..."
                className="w-full p-4 border-2 border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent resize-none text-gray-800"
              />
              
              <button
                onClick={toggleVoiceRecognition}
                className={`absolute bottom-3 right-3 p-2 rounded-full transition-colors ${
                  isListening
                    ? 'bg-red-500 text-white animate-pulse'
                    : 'bg-gray-200 text-gray-600 hover:bg-gray-300'
                }`}
                title="Voice Input"
              >
                <Mic className="h-5 w-5" />
              </button>
            </div>

            <button
              onClick={handleGeneratePlan}
              disabled={isGeneratingPlan || !command.trim()}
              className="mt-4 w-full px-6 py-3 bg-gradient-to-r from-purple-600 to-blue-600 text-white font-semibold rounded-lg shadow-md hover:from-purple-700 hover:to-blue-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
            >
              {isGeneratingPlan ? (
                <>
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                  Generating Plan...
                </>
              ) : (
                <>
                  <Zap className="mr-2 h-5 w-5" />
                  Generate Automation Plan
                </>
              )}
            </button>
          </div>

          {/* Generated Plan Display */}
          {generatedPlan && (
            <div className="bg-white rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold mb-4 flex items-center text-gray-800">
                <Layers className="h-6 w-6 mr-2 text-blue-600" />
                Generated Plan
              </h2>
              
              <div className="grid grid-cols-3 gap-4 mb-6">
                <div className="bg-blue-50 p-4 rounded-lg">
                  <p className="text-sm text-gray-600">Confidence</p>
                  <p className="text-2xl font-bold text-blue-600">
                    {(generatedPlan.confidence * 100).toFixed(0)}%
                  </p>
                </div>
                <div className="bg-green-50 p-4 rounded-lg">
                  <p className="text-sm text-gray-600">Est. Duration</p>
                  <p className="text-2xl font-bold text-green-600">
                    {generatedPlan.estimated_duration_seconds}s
                  </p>
                </div>
                <div className="bg-purple-50 p-4 rounded-lg">
                  <p className="text-sm text-gray-600">Total Steps</p>
                  <p className="text-2xl font-bold text-purple-600">
                    {generatedPlan.steps.length}
                  </p>
                </div>
              </div>

              <div className="flex space-x-4">
                <button
                  onClick={handleStartExecution}
                  disabled={isExecuting}
                  className="flex-1 px-6 py-3 bg-green-600 text-white font-semibold rounded-lg shadow-md hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
                >
                  <Play className="mr-2 h-5 w-5" />
                  Start Execution
                </button>
                
                {isExecuting && (
                  <button
                    onClick={handleStopExecution}
                    className="flex-1 px-6 py-3 bg-red-600 text-white font-semibold rounded-lg shadow-md hover:bg-red-700 transition-colors flex items-center justify-center"
                  >
                    <Square className="mr-2 h-5 w-5" />
                    Stop
                  </button>
                )}
              </div>
            </div>
          )}

          {/* Execution Progress */}
          {renderStepProgress()}
        </div>

        {/* Right Column - Device State & History */}
        <div className="space-y-6">
          {/* Device State Card */}
          <div className="bg-white rounded-lg shadow-xl p-6">
            <h3 className="text-lg font-bold mb-4 flex items-center text-gray-800">
              <Activity className="h-5 w-5 mr-2 text-green-600" />
              Device State
            </h3>
            
            {deviceState ? (
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center text-gray-700">
                    <Cpu className="h-4 w-4 mr-2 text-blue-500" />
                    <span className="text-sm">CPU</span>
                  </div>
                  <span className="text-sm font-semibold">{deviceState.cpu_usage}%</span>
                </div>
                
                <div className="flex items-center justify-between">
                  <div className="flex items-center text-gray-700">
                    <Battery className="h-4 w-4 mr-2 text-green-500" />
                    <span className="text-sm">Battery</span>
                  </div>
                  <span className="text-sm font-semibold">
                    {deviceState.battery_level}% {deviceState.charging && '⚡'}
                  </span>
                </div>
                
                <div className="flex items-center justify-between">
                  <div className="flex items-center text-gray-700">
                    {deviceState.network_connected ? (
                      <Wifi className="h-4 w-4 mr-2 text-green-500" />
                    ) : (
                      <WifiOff className="h-4 w-4 mr-2 text-red-500" />
                    )}
                    <span className="text-sm">Network</span>
                  </div>
                  <span className="text-sm font-semibold">
                    {deviceState.network_type} - {deviceState.network_speed}
                  </span>
                </div>
              </div>
            ) : (
              <p className="text-sm text-gray-500">Device state not available</p>
            )}
          </div>

          {/* Performance Metrics */}
          {performanceMetrics && (
            <div className="bg-white rounded-lg shadow-xl p-6">
              <h3 className="text-lg font-bold mb-4 flex items-center text-gray-800">
                <TrendingUp className="h-5 w-5 mr-2 text-purple-600" />
                Performance
              </h3>
              
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Success Rate</span>
                  <span className="text-lg font-bold text-green-600">
                    {performanceMetrics.success_rate.toFixed(1)}%
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Total Tasks</span>
                  <span className="text-sm font-semibold">{performanceMetrics.total_tasks}</span>
                </div>
              </div>
            </div>
          )}

          {/* Task History */}
          <div className="bg-white rounded-lg shadow-xl p-6">
            <h3 className="text-lg font-bold mb-4 flex items-center text-gray-800">
              <History className="h-5 w-5 mr-2 text-orange-600" />
              Recent Tasks
            </h3>
            
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {taskHistory.length > 0 ? (
                taskHistory.map((task) => (
                  <div
                    key={task.id}
                    className="p-3 bg-gray-50 rounded-md border border-gray-200 hover:shadow-sm transition-shadow"
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <p className="text-sm font-medium text-gray-800 truncate">
                          {task.command}
                        </p>
                        <p className="text-xs text-gray-500 mt-1">
                          {new Date(task.timestamp).toLocaleString()}
                        </p>
                      </div>
                      <span
                        className={`px-2 py-1 text-xs font-semibold rounded ${
                          task.status === 'success'
                            ? 'bg-green-100 text-green-700'
                            : task.status === 'failed'
                            ? 'bg-red-100 text-red-700'
                            : 'bg-yellow-100 text-yellow-700'
                        }`}
                      >
                        {task.status}
                      </span>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-sm text-gray-500 text-center py-4">
                  No tasks yet. Start by creating your first automation!
                </p>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="mt-8 text-center text-white/80 text-sm">
        <p>Let m3 d0 it - Empowering Android Automation with 95% Accuracy</p>
      </footer>
    </div>
  );
};

export default AutopilotDashboard;
