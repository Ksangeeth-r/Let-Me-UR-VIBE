# MacroDroid Integration Guide

## Overview
This guide explains how to set up MacroDroid on your Android device to work with the "Let m3 d0 it" Autopilot system.

## Prerequisites
- Android device (Android 7.0+)
- MacroDroid app installed from Google Play Store
- Network connection between your device and the autopilot server
- Accessibility Service permissions enabled

## Step 1: Install MacroDroid
1. Open Google Play Store on your Android device
2. Search for "MacroDroid - Device Automation"
3. Install the app
4. Open MacroDroid and complete the initial setup

## Step 2: Enable Required Permissions
MacroDroid needs these permissions for autopilot to work:

1. **Accessibility Service**
   - Go to Settings → Accessibility
   - Find MacroDroid
   - Enable the accessibility service

2. **Display Over Other Apps**
   - Go to Settings → Apps → Special Access
   - Select "Display over other apps"
   - Find MacroDroid and enable it

3. **Usage Access**
   - Go to Settings → Apps → Special Access
   - Select "Usage access"
   - Find MacroDroid and enable it

4. **Notification Access**
   - Go to Settings → Apps → Special Access
   - Select "Notification access"
   - Find MacroDroid and enable it

## Step 3: Create Webhook Receiver Macro

### Create the Main Webhook Macro:

1. Open MacroDroid
2. Tap the **+** button to create a new macro
3. Name it: "Autopilot Webhook Receiver"

### Add Trigger:
1. Select **Triggers** tab
2. Choose **Connectivity** → **Webhook (URL)**
3. Create a webhook URL:
   - This will generate a unique URL like: `https://trigger.macrodroid.com/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx/autopilot`
4. **Important**: Copy this URL - you'll need it in the web interface settings

### Add Actions:
1. Select **Actions** tab
2. Add these actions in order:

#### Action 1: Get JSON from Webhook
   - Action: **Variables** → **Set Variable**
   - Variable Type: **String**
   - Variable Name: `webhook_payload`
   - Value: `{lv=webhook_json}` (This captures the incoming JSON)

#### Action 2: Parse Command Type
   - Action: **Variables** → **Set Variable**
   - Variable Type: **String**
   - Variable Name: `command_type`
   - Value: Use JSON extraction: `{lv=webhook_payload, extract=type}`

#### Action 3: Conditional Logic
   - Action: **Flow Control** → **If/Then/Else**
   - Condition: `{lv=command_type}` equals `execute_step_advanced`

#### Action 4: Execute Automation Step
   - Action: **UI Interaction** → **Click Screen Coordinate**
   - Or **UI Interaction** → **Type Text**
   - Or **Applications** → **Launch Application**
   - *Configure based on the step type from webhook*

#### Action 5: Capture Screenshot (Optional)
   - Action: **Screen** → **Take Screenshot**
   - Save to: `/sdcard/MacroDroid/Screenshots/autopilot_{timestamp}.png`

#### Action 6: Send Response Back
   - Action: **Connectivity** → **HTTP Request**
   - Method: **POST**
   - URL: `[YOUR_SERVER_URL]/api/webhook/macrodroid`
   - Body: 
   ```json
   {
     "type": "step_completed",
     "task_id": "{lv=task_id}",
     "step_id": "{lv=step_id}",
     "status": "success",
     "timestamp": "{datetime}"
   }
   ```

## Step 4: Create Helper Macros

### Macro: "Capture UI Hierarchy"
**Trigger:** Webhook URL (separate endpoint)
**Actions:**
1. Use Accessibility Service to capture UI tree
2. Send UI hierarchy JSON to server

### Macro: "Get Device State"
**Trigger:** Periodic (every 10 seconds) or Webhook
**Actions:**
1. Get battery level: `{battery_pct}`
2. Get network type: `{network_type}`
3. Get CPU usage (if available via plugin)
4. Send device state to server:
   ```json
   {
     "type": "device_state_update",
     "device_state": {
       "cpu_usage": 45,
       "battery_level": "{battery_pct}",
       "charging": "{is_charging}",
       "network_connected": true,
       "network_type": "{network_type}",
       "network_speed": "Fast",
       "available_memory_mb": 2048,
       "total_memory_mb": 4096,
       "memory_usage_percent": 50,
       "screen_on": true
     }
   }
   ```

### Macro: "Emergency Stop"
**Trigger:** Shake Device OR Volume Down 3x
**Actions:**
1. Cancel all running macros
2. Send stop signal to server
3. Show notification: "Autopilot Stopped"

## Step 5: Advanced Element Finding

### Using OCR Plugin:
1. Install **MacroDroid OCR Plugin** from Play Store
2. In your macro, add:
   - Action: **Plugin** → **OCR Plugin** → **Detect Text**
   - Save result to variable: `{lv=ocr_text}`

### Using Accessibility Service:
1. Action: **Accessibility** → **Find UI Element**
2. Methods:
   - By Text: `{lv=target_text}`
   - By Resource ID: `{lv=resource_id}`
   - By Content Description: `{lv=content_desc}`

## Step 6: Connect to Web Interface

1. Open the "Let m3 d0 it" web interface
2. Click **Settings** (gear icon)
3. Enter your MacroDroid Webhook URL
4. Enter a webhook secret (for security)
5. Save settings

## Step 7: Testing

### Test Basic Connection:
1. In web interface, enter command: "Open Settings"
2. Click "Generate Automation Plan"
3. Review the plan
4. Click "Start Execution"
5. MacroDroid should receive the webhook and execute

### Test with Screenshot Analysis:
1. Command: "Find and click the Send button"
2. MacroDroid will:
   - Take screenshot
   - Send to server for AI analysis
   - Receive coordinates
   - Click the button

## Troubleshooting

### Issue: Macro not triggering
**Solution:**
- Verify webhook URL is correct
- Check internet connection
- Ensure MacroDroid has all required permissions
- Check MacroDroid logs (Menu → Log)

### Issue: UI elements not found
**Solution:**
- Enable Accessibility Service
- Try different finding strategies (text, ID, coordinate)
- Use AI vision fallback

### Issue: Actions failing
**Solution:**
- Increase delays between actions
- Check if target app requires specific permissions
- Verify screen is on and unlocked

### Issue: No device state updates
**Solution:**
- Enable periodic device state macro
- Check network connectivity
- Verify server URL is correct

## Security Considerations

1. **Webhook Secret**: Always use a strong webhook secret
2. **HTTPS**: Use HTTPS for server communication
3. **Permissions**: Only grant necessary permissions
4. **Network**: Use secure network connections

## Advanced Features

### Adaptive Timing:
MacroDroid can adjust delays based on device state:
```
If {battery_pct} < 20:
    Set delay to 3000ms
Else if {cpu_usage} > 80:
    Set delay to 2000ms
Else:
    Set delay to 1000ms
```

### Multi-Strategy Element Finding:
```
Try 1: Find by text "{target_text}"
If not found:
    Try 2: Find by resource ID "{resource_id}"
If not found:
    Try 3: Use AI vision to locate element
If not found:
    Try 4: Use coordinate fallback
If not found:
    Report failure and retry
```

### Learning from Success:
When a step succeeds, MacroDroid can:
1. Log the successful method
2. Send success data to server
3. Server updates learning patterns
4. Future attempts prioritize successful methods

## Example Macros

### Example 1: Send WhatsApp Message
```
Trigger: Webhook (type: execute_step_advanced)
Actions:
1. Open WhatsApp
2. Wait 2000ms
3. Click search (by AI vision)
4. Type contact name
5. Click contact (by text match)
6. Type message
7. Click send button
8. Send success to server
```

### Example 2: Check Bank Balance
```
Trigger: Webhook
Actions:
1. Open banking app
2. Wait for login screen (verify with AI)
3. Enter credentials (from secure vault)
4. Navigate to balance
5. Take screenshot
6. Send to server for OCR
7. Extract balance amount
8. Return balance to server
```

## Resources

- [MacroDroid Documentation](https://www.macrodroid.com/documentation/)
- [Accessibility Service Guide](https://developer.android.com/guide/topics/ui/accessibility)
- [Webhook Integration](https://www.macrodroid.com/documentation/webhooks)

## Support

If you need help:
1. Check MacroDroid logs (Menu → Log)
2. Check server logs for webhook issues
3. Join MacroDroid community forum
4. Review this guide step-by-step

## Updates

This guide is for:
- MacroDroid Version: 5.x+
- Android Version: 7.0+
- Last Updated: 2025

Remember to update MacroDroid regularly to get the latest features and improvements!
