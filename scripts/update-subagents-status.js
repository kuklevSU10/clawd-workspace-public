#!/usr/bin/env node
/**
 * Скрипт для обновления status.json с информацией о субагентах
 * Запускается автоматически каждую секунду через cron или вручную
 */

import { execSync } from 'child_process';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const DASHBOARD_DIR = path.join(__dirname, '..', 'dashboard');
const STATUS_FILE = path.join(DASHBOARD_DIR, 'status.json');

function getSubagentsList() {
    try {
        // Получаем список сессий через clawdbot CLI
        const output = execSync('clawdbot sessions list --json', {
            encoding: 'utf-8',
            maxBuffer: 10 * 1024 * 1024
        });
        
        const sessions = JSON.parse(output);
        
        // Фильтруем только субагенты
        const subagents = sessions.sessions
            .filter(s => s.label || s.key.includes('subagent'))
            .map(agent => ({
                sessionKey: agent.key,
                label: agent.label || 'unnamed',
                status: determineStatus(agent),
                tokens: agent.totalTokens || 0,
                messages: agent.messages ? agent.messages.length : 0,
                lastUpdate: new Date(agent.updatedAt).toLocaleTimeString('ru-RU'),
                task: extractTask(agent)
            }));

        return subagents;
    } catch (error) {
        console.error('Ошибка получения списка субагентов:', error.message);
        return [];
    }
}

function determineStatus(agent) {
    // Простая логика определения статуса
    if (!agent.messages || agent.messages.length === 0) return 'pending';
    
    const lastMessage = agent.messages[agent.messages.length - 1];
    
    // Если последнее сообщение содержит toolCall - работает
    if (lastMessage.content && lastMessage.content.some(c => c.type === 'toolCall')) {
        return 'running';
    }
    
    // Если давно не обновлялся (>5 минут) - timeout
    const timeSinceUpdate = Date.now() - agent.updatedAt;
    if (timeSinceUpdate > 5 * 60 * 1000) {
        return 'timeout';
    }
    
    return 'running';
}

function extractTask(agent) {
    if (!agent.messages || agent.messages.length === 0) return 'Нет задачи';
    
    const firstUserMessage = agent.messages.find(m => m.role === 'user');
    if (firstUserMessage && firstUserMessage.content) {
        const textContent = firstUserMessage.content.find(c => c.type === 'text');
        if (textContent) {
            return textContent.text;
        }
    }
    
    return 'Задача не определена';
}

function main() {
    // Создаем директорию если не существует
    if (!fs.existsSync(DASHBOARD_DIR)) {
        fs.mkdirSync(DASHBOARD_DIR, { recursive: true });
    }

    const agents = getSubagentsList();
    
    const status = {
        timestamp: new Date().toISOString(),
        agents: agents
    };

    fs.writeFileSync(STATUS_FILE, JSON.stringify(status, null, 2));
    console.log(`✅ Обновлено: ${agents.length} субагентов`);
}

// Запуск
main();
