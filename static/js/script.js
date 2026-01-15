class TrashClassificationApp {
    constructor() {
        this.notifications = [];
        this.config = {
            lidResetTime: 2000,
            maxNotifications: 5,
            statusPollingInterval: 3000 // Poll every 3 seconds
        };
        this.statusPollInterval = null;
        this.init();
    }

    init() {
        this.setupNotificationSystem();
        this.setupEventListeners();
        this.setupDragAndDrop();
        this.startStatusPolling();
        this.checkSystemStatus(); // Initial check
    }

    setupNotificationSystem() {
        if (!document.getElementById('notification-container')) {
            const container = document.createElement('div');
            container.id = 'notification-container';
            container.className = 'notification-container';
            document.body.appendChild(container);
        }
    }

    showNotification(message, type = 'info', duration = 5000) {
        const container = document.getElementById('notification-container');
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <i class="fas ${this.getNotificationIcon(type)}"></i>
                <span>${message}</span>
            </div>
            <button class="notification-close">&times;</button>
        `;

        container.appendChild(notification);

        const notificationId = Date.now();
        this.notifications.push({ id: notificationId, element: notification });

        notification.querySelector('.notification-close').addEventListener('click', () => {
            this.removeNotification(notificationId);
        });

        setTimeout(() => {
            this.removeNotification(notificationId);
        }, duration);

        if (this.notifications.length > this.config.maxNotifications) {
            this.removeNotification(this.notifications[0].id);
        }

        return notificationId;
    }

    getNotificationIcon(type) {
        const icons = {
            'success': 'fa-check-circle',
            'error': 'fa-exclamation-circle',
            'warning': 'fa-exclamation-triangle',
            'info': 'fa-info-circle'
        };
        return icons[type] || 'fa-info-circle';
    }

    removeNotification(id) {
        const index = this.notifications.findIndex(n => n.id === id);
        if (index > -1) {
            const notification = this.notifications[index];
            notification.element.style.opacity = '0';
            notification.element.style.transform = 'translateX(100%)';
            
            setTimeout(() => {
                if (notification.element.parentNode) {
                    notification.element.parentNode.removeChild(notification.element);
                }
                this.notifications.splice(index, 1);
            }, 300);
        }
    }

    setupEventListeners() {
        // File input change listeners
        document.getElementById('recyclable-upload').addEventListener('change', (e) => this.handleFileUpload(e, 'recyclable'));
        document.getElementById('non-recyclable-upload').addEventListener('change', (e) => this.handleFileUpload(e, 'non-recyclable'));
        
        // Click listeners for upload areas
        document.querySelectorAll('.upload-area').forEach(area => {
            area.addEventListener('click', (e) => {
                // Don't trigger if clicking on child elements
                if (e.target.tagName === 'INPUT') return;
                
                const binType = area.dataset.bin;
                const inputId = `${binType}-upload`;
                document.getElementById(inputId).click();
            });
        });
    }

    setupDragAndDrop() {
        document.querySelectorAll('.upload-area').forEach(area => {
            area.addEventListener('dragover', (e) => {
                e.preventDefault();
                area.style.borderColor = '#3498db';
                area.style.background = '#f8f9fa';
                area.classList.add('drag-over');
            });

            area.addEventListener('dragleave', (e) => {
                e.preventDefault();
                area.style.borderColor = '#bdc3c7';
                area.style.background = '';
                area.classList.remove('drag-over');
            });

            area.addEventListener('drop', (e) => {
                e.preventDefault();
                area.style.borderColor = '#bdc3c7';
                area.style.background = '';
                area.classList.remove('drag-over');
                
                const binType = area.dataset.bin;
                const file = e.dataTransfer.files[0];
                if (file && file.type.startsWith('image/')) {
                    this.uploadImage(file, binType);
                } else {
                    this.showNotification('Please drop an image file', 'warning');
                }
            });
        });
    }

    async handleFileUpload(event, binType) {
        const file = event.target.files[0];
        if (file) {
            await this.uploadImage(file, binType);
        }
        event.target.value = '';
    }

    async uploadImage(file, binType) {
        const formData = new FormData();
        formData.append('image', file);
        formData.append('bin_type', binType);

        try {
            const response = await fetch('/classify', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const result = await response.json();

            if (result && result.success) {
                this.displayResult(result, binType);
                this.updateBinStatus(binType, result.is_correct);
                this.showNotification('Image classified successfully!', 'success');
            } else {
                this.showNotification(result?.error || 'Classification failed', 'error');
            }
        } catch (error) {
            console.error('Upload error:', error);
            this.showNotification('Failed to upload image. Please try again.', 'error');
        }
    }

    displayResult(result, binType) {
        const container = document.getElementById('result-container');
        
        // Check for the "no-result" placeholder
        const noResultElement = container.querySelector('.no-result');
        if (noResultElement) {
            container.innerHTML = '';
        }

        const resultItem = document.createElement('div');
        resultItem.className = 'result-item';
        const isCorrect = result.is_correct ? 'correct' : 'incorrect';

        resultItem.innerHTML = `
            <img src="${result.image_data}" class="result-image" alt="Uploaded trash">
            <div class="result-details">
                <h4>Classification Result</h4>
                <p><strong>Prediction:</strong> ${result.prediction}</p>
                <p><strong>Confidence:</strong> ${result.confidence}%</p>
                <p><strong>Bin Selected:</strong> ${binType}</p>
                <p class="result-${isCorrect}">
                    <i class="fas fa-${result.is_correct ? 'check-circle' : 'times-circle'}"></i>
                    ${result.message}
                </p>
                <p><small>${new Date().toLocaleTimeString()}</small></p>
            </div>
        `;

        container.insertBefore(resultItem, container.firstChild);

        // Keep only last 5 results
        const items = container.getElementsByClassName('result-item');
        if (items.length > 5) {
            container.removeChild(items[items.length - 1]);
        }
    }

    updateBinStatus(binType, isCorrect) {
        const light = document.getElementById(`${binType}-light`);
        const lightInner = light?.querySelector('div');
        const lid = document.querySelector(`#${binType}-bin .lid`);
        const resultDiv = document.getElementById(`${binType}-result`);

        if (!lightInner || !lid || !resultDiv) return;

        // Reset
        lightInner.className = 'light-off';
        lid.classList.remove('lid-open');

        if (isCorrect) {
            lightInner.className = 'light-on light-green';
            lid.classList.add('lid-open');
            resultDiv.textContent = '✓ Correct! Bin opened.';
            resultDiv.style.color = '#27ae60';
        } else {
            lightInner.className = 'light-on light-red';
            resultDiv.textContent = '✗ Wrong bin! Please use other bin.';
            resultDiv.style.color = '#e74c3c';
        }

        // Reset after delay
        setTimeout(() => {
            lightInner.className = 'light-off';
            lid.classList.remove('lid-open');
            resultDiv.textContent = 'Waiting for classification...';
            resultDiv.style.color = '';
        }, this.config.lidResetTime);
    }

    startStatusPolling() {
        if (this.statusPollInterval) clearInterval(this.statusPollInterval);
        
        this.statusPollInterval = setInterval(() => {
            this.checkSystemStatus();
        }, this.config.statusPollingInterval);
    }

    async checkSystemStatus() {
        try {
            const response = await fetch('/get_training_status');
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const status = await response.json();
            
            // Debug log
            console.log('Status update:', status);

            // Update all status elements
            this.updateStatusDisplay(status);
            
        } catch (error) {
            console.error('Failed to check system status:', error);
            this.updateStatusOffline();
        }
    }

    updateStatusDisplay(status) {
        // Update master server
        document.getElementById('training-round').textContent = status.round;
        
        // Update global accuracy
        const globalAccuracyElement = document.getElementById('global-accuracy');
        if (status.global_accuracy !== null && status.global_accuracy !== undefined) {
            globalAccuracyElement.textContent = (status.global_accuracy * 100).toFixed(2);
        } else {
            globalAccuracyElement.textContent = 'N/A';
        }
        
        // Update last update time
        const lastUpdateElement = document.getElementById('last-update');
        if (status.last_update) {
            lastUpdateElement.textContent = status.last_update;
        } else {
            lastUpdateElement.textContent = 'N/A';
        }
        
        // Update master status
        const masterStatusElement = document.getElementById('master-status');
        if (status.master && status.master.status === 'online') {
            masterStatusElement.textContent = 'Online';
            masterStatusElement.className = 'status-online';
        } else {
            masterStatusElement.textContent = 'Offline';
            masterStatusElement.className = 'status-offline';
        }
        
        // Update Agent 1
        const agent1StatusElement = document.getElementById('agent1-status');
        const agent1LossElement = document.getElementById('agent1-loss');
        
        if (status.agents && status.agents.agent1) {
            const agent1 = status.agents.agent1;
            agent1StatusElement.textContent = agent1.status.charAt(0).toUpperCase() + agent1.status.slice(1);
            agent1StatusElement.className = agent1.status === 'online' ? 'status-online' : 'status-offline';
            
            if (agent1.loss !== null && agent1.loss !== undefined) {
                agent1LossElement.textContent = agent1.loss.toFixed(4);
            } else {
                agent1LossElement.textContent = 'N/A';
            }
        }
        
        // Update Agent 2
        const agent2StatusElement = document.getElementById('agent2-status');
        const agent2LossElement = document.getElementById('agent2-loss');
        
        if (status.agents && status.agents.agent2) {
            const agent2 = status.agents.agent2;
            agent2StatusElement.textContent = agent2.status.charAt(0).toUpperCase() + agent2.status.slice(1);
            agent2StatusElement.className = agent2.status === 'online' ? 'status-online' : 'status-offline';
            
            if (agent2.loss !== null && agent2.loss !== undefined) {
                agent2LossElement.textContent = agent2.loss.toFixed(4);
            } else {
                agent2LossElement.textContent = 'N/A';
            }
        }
    }

    updateStatusOffline() {
        // Set all status to offline when cannot fetch
        document.getElementById('master-status').textContent = 'Offline';
        document.getElementById('master-status').className = 'status-offline';
        
        document.getElementById('agent1-status').textContent = 'Offline';
        document.getElementById('agent1-status').className = 'status-offline';
        
        document.getElementById('agent2-status').textContent = 'Offline';
        document.getElementById('agent2-status').className = 'status-offline';
    }

    destroy() {
        if (this.statusPollInterval) clearInterval(this.statusPollInterval);
        this.notifications.forEach(notification => {
            if (notification.element.parentNode) notification.element.parentNode.removeChild(notification.element);
        });
        this.notifications = [];
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.app = new TrashClassificationApp();
});

// Add notification styles
const notificationStyles = `
.notification-container {
    position: fixed;
    top: 20px;
    right: 20px;
    z-index: 1000;
    max-width: 350px;
}

.notification {
    background: white;
    border-radius: 8px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    margin-bottom: 10px;
    padding: 15px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    animation: slideIn 0.3s ease-out;
    transition: all 0.3s ease;
    border-left: 4px solid;
}

.notification-success {
    border-left-color: #27ae60;
}

.notification-error {
    border-left-color: #e74c3c;
}

.notification-warning {
    border-left-color: #f39c12;
}

.notification-info {
    border-left-color: #3498db;
}

.notification-content {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: 1;
}

.notification i {
    font-size: 1.2em;
}

.notification-success i {
    color: #27ae60;
}

.notification-error i {
    color: #e74c3c;
}

.notification-warning i {
    color: #f39c12;
}

.notification-info i {
    color: #3498db;
}

.notification-close {
    background: none;
    border: none;
    font-size: 1.5em;
    cursor: pointer;
    color: #7f8c8d;
    padding: 0 0 0 10px;
    transition: color 0.2s;
}

.notification-close:hover {
    color: #34495e;
}

@keyframes slideIn {
    from {
        transform: translateX(100%);
        opacity: 0;
    }
    to {
        transform: translateX(0);
        opacity: 1;
    }
}

.drag-over {
    background-color: rgba(76, 175, 80, 0.2) !important;
    border-color: #4CAF50 !important;
}
`;

// Inject styles
const styleSheet = document.createElement("style");
styleSheet.type = "text/css";
styleSheet.innerText = notificationStyles;
document.head.appendChild(styleSheet);