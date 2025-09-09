package ui;

/**
 * Button handling utilities for automation
 */
public class ButtonHandler {
    
    /**
     * Click on a UI element by selector
     * @param selector CSS selector for the element
     */
    public void clickElement(String selector) {
        // Implementation here
        System.out.println("Clicking element: " + selector);
    }
    
    /**
     * Click on a UI element with timeout
     * @param selector CSS selector for the element
     * @param timeout Timeout in seconds
     */
    public void clickElement(String selector, String timeout) {
        // Implementation here
        System.out.println("Clicking element: " + selector + " with timeout: " + timeout);
    }
    
    /**
     * Double click on an element
     * @param selector CSS selector for the element
     */
    public void doubleClick(String selector) {
        // Implementation here
        System.out.println("Double clicking element: " + selector);
    }
}
