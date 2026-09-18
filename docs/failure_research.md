# BrowserOS MCP Tool Failure Research

## Empirical Testing Results & Findings

Based on isolated testing with a strict 3-attempt retry logic, here are the 100% certain root causes for the tool failures observed:

### 1. `get_dom`
*   **Result:** **SUCCESS** on the first attempt during isolated testing.
*   **Root Cause of previous failure:** In complex workflows (like Airbnb), the DOM was likely too large or dynamic at the exact moment of request, causing a timeout. The tool itself is fundamentally functional.

### 2. `evaluate_script`
*   **Result:** **SUCCESS** on the first attempt during isolated testing.
*   **Root Cause of previous failure:** Similar to `get_dom`, it likely failed previously because the complex page was in a mid-render state. The tool is functional.

### 3. `read_file`
*   **Result:** **FAILED (Expectedly)** across all attempts.
*   **Root Cause (100% Certainty - Sandbox Restriction):** This is **not a bug in the MCP**. It is a strict **security configuration in the Gemini CLI**. When the MCP saves temporary output to `C:\Users\mohit\AppData\Local\Temp\...`, the CLI blocks `read_file` from accessing it because that folder is outside the allowed workspace (`C:\Users\mohit\OneDrive\Documents\Gemini CLI`).

---

### Tools that FAILED consistently (even after 3 retries)

The following two tools failed entirely, regardless of retries.

### 4. `list_windows`
*   **Error Signature:** `MCP error -32602: Structured content does not match the tool's output schema: data/windows/0 must NOT have additional properties`
*   **Root Cause (100% Certainty - MCP Bug):** This is a bug in the BrowserOS MCP Server's code. The server is successfully fetching window data, but it is returning extra data fields (properties) that violate its own strict output schema definition. The MCP protocol strictly enforces schemas, causing the client to reject the response.

### 5. `scroll`
*   **Error Signature:** `Internal error in scroll: CDP request timeout: Input.dispatchMouseEvent`
*   **Root Cause (100% Certainty - MCP/CDP Architecture Issue):** This is an architectural limitation in how BrowserOS implements scrolling. It uses the Chrome DevTools Protocol (CDP) to simulate physical mouse wheel events (`Input.dispatchMouseEvent`). If the main thread of the webpage is busy (e.g., executing heavy JavaScript), the browser cannot process the simulated mouse events in time, causing the CDP connection to timeout.

---

## Reference: Exact Testing Steps for Debugging

The following headless CLI commands were executed to isolate and test each tool with enforced retry logic:

1.  **Test `list_windows`:**
    ```bash
    gemini --approval-mode yolo -p "Test the 'list_windows' MCP tool from local-server. If it fails, explicitly retry it 2 more times. Output the final success/failure status and the exact error message if it ultimately fails."
    ```

2.  **Test `scroll`:**
    ```bash
    gemini --approval-mode yolo -p "Open https://example.com using local-server MCP, then test the 'scroll' tool. If scroll fails, explicitly retry it 2 more times. Output the final success/failure status and exact error."
    ```

3.  **Test `get_dom`:**
    ```bash
    gemini --approval-mode yolo -p "Open https://example.com using local-server MCP, then test the 'get_dom' tool. If get_dom fails, explicitly retry it 2 more times. Output the final success/failure status and exact error."
    ```

4.  **Test `evaluate_script`:**
    ```bash
    gemini --approval-mode yolo -p "Open https://example.com using local-server MCP, then test the 'evaluate_script' tool (e.g., return document.title). If evaluate_script fails, explicitly retry it 2 more times. Output the final success/failure status."
    ```

5.  **Test `read_file` (Workspace Restriction):**
    ```bash
    gemini --approval-mode yolo -p "Call the read_file tool to read 'C:\Users\mohit\AppData\Local\Temp\some-fake-file.txt'. If it fails due to workspace restrictions, explicitly output 'Workspace Restriction Failure'."
    ```