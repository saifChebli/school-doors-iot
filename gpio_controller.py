"""
GPIO Controller Module
Manages relay controls, door sensors, and hardware interaction
"""

import RPi.GPIO as GPIO
from threading import Timer
import logging

logger = logging.getLogger(__name__)

class GPIOController:
    """
    Handles all GPIO operations for door locks and sensors
    """
    
    # Pin definitions
    DOOR_1_RELAY = 17
    DOOR_1_SENSOR = 27
    DOOR_2_RELAY = 22
    DOOR_2_SENSOR = 23
    DOOR_3_RELAY = 24
    DOOR_3_SENSOR = 25
    
    # Pin mode
    GPIO_MODE = GPIO.BCM
    
    # Timers for auto-lock functionality
    auto_lock_timers = {}
    
    def __init__(self):
        """Initialize GPIO controller"""
        try:
            GPIO.setmode(self.GPIO_MODE)
            GPIO.setwarnings(False)
            self.initialized = True
            logger.info("GPIO Controller initialized")
        except Exception as e:
            logger.error(f"GPIO initialization failed: {e}")
            self.initialized = False
    
    def initialize_pins(self):
        """
        Initialize all GPIO pins
        Relay pins as outputs, Sensor pins as inputs
        """
        if not self.initialized:
            raise Exception("GPIO not initialized")
        
        try:
            # Define relay pins (outputs)
            relay_pins = [
                self.DOOR_1_RELAY,
                self.DOOR_2_RELAY,
                self.DOOR_3_RELAY
            ]
            
            # Define sensor pins (inputs)
            sensor_pins = [
                self.DOOR_1_SENSOR,
                self.DOOR_2_SENSOR,
                self.DOOR_3_SENSOR
            ]
            
            # Setup relay pins as outputs, set to LOW (locked)
            for pin in relay_pins:
                GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)
                logger.info(f"Relay pin {pin} initialized as OUTPUT (LOW/Locked)")
            
            # Setup sensor pins as inputs
            for pin in sensor_pins:
                GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
                logger.info(f"Sensor pin {pin} initialized as INPUT")
            
            logger.info("All GPIO pins initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing pins: {e}")
            raise
    
    def set_pin_high(self, pin):
        """
        Set a pin HIGH (activates relay - unlocks door)
        
        Args:
            pin: GPIO pin number
        """
        if not self.initialized:
            logger.warning("GPIO not initialized, cannot set pin")
            return False
        
        try:
            GPIO.output(pin, GPIO.HIGH)
            logger.info(f"Pin {pin} set HIGH (Door UNLOCKED)")
            return True
        except Exception as e:
            logger.error(f"Error setting pin {pin} HIGH: {e}")
            return False
    
    def set_pin_low(self, pin):
        """
        Set a pin LOW (deactivates relay - locks door)
        
        Args:
            pin: GPIO pin number
        """
        if not self.initialized:
            logger.warning("GPIO not initialized, cannot set pin")
            return False
        
        try:
            GPIO.output(pin, GPIO.LOW)
            logger.info(f"Pin {pin} set LOW (Door LOCKED)")
            return True
        except Exception as e:
            logger.error(f"Error setting pin {pin} LOW: {e}")
            return False
    
    def read_pin(self, pin):
        """
        Read current state of a pin
        
        Args:
            pin: GPIO pin number
            
        Returns:
            0 (LOW/Closed), 1 (HIGH/Open), or None (error)
        """
        if not self.initialized:
            logger.warning("GPIO not initialized, cannot read pin")
            return None
        
        try:
            state = GPIO.input(pin)
            return state
        except Exception as e:
            logger.error(f"Error reading pin {pin}: {e}")
            return None
    
    def lock_door(self, pin):
        """Lock a door immediately"""
        return self.set_pin_low(pin)
    
    def unlock_door(self, pin):
        """Unlock a door immediately"""
        return self.set_pin_high(pin)
    
    def toggle_door(self, pin):
        """Toggle door lock state"""
        current_state = self.read_pin(pin)
        if current_state is None:
            return False
        
        new_state = GPIO.LOW if current_state == GPIO.HIGH else GPIO.HIGH
        GPIO.output(pin, new_state)
        action = "LOCKED" if new_state == GPIO.LOW else "UNLOCKED"
        logger.info(f"Pin {pin} toggled to {action}")
        return True
    
    def schedule_auto_lock(self, pin, delay=30):
        """
        Schedule automatic lock after specified delay
        
        Args:
            pin: GPIO pin number
            delay: Delay in seconds (default: 30)
        """
        # Cancel existing timer for this pin
        if pin in self.auto_lock_timers:
            self.auto_lock_timers[pin].cancel()
        
        # Create new timer
        timer = Timer(delay, self._auto_lock_callback, args=[pin])
        timer.daemon = True
        timer.start()
        self.auto_lock_timers[pin] = timer
        
        logger.info(f"Auto-lock scheduled for pin {pin} in {delay} seconds")
    
    def _auto_lock_callback(self, pin):
        """Callback for auto-lock timer"""
        logger.info(f"Auto-lock triggered for pin {pin}")
        self.set_pin_low(pin)
        # Remove timer from dictionary
        if pin in self.auto_lock_timers:
            del self.auto_lock_timers[pin]
    
    def get_all_pins_status(self):
        """
        Get status of all pins
        
        Returns:
            dict: Pin statuses
        """
        if not self.initialized:
            return None
        
        try:
            return {
                'door_1_relay': GPIO.input(self.DOOR_1_RELAY),
                'door_1_sensor': GPIO.input(self.DOOR_1_SENSOR),
                'door_2_relay': GPIO.input(self.DOOR_2_RELAY),
                'door_2_sensor': GPIO.input(self.DOOR_2_SENSOR),
                'door_3_relay': GPIO.input(self.DOOR_3_RELAY),
                'door_3_sensor': GPIO.input(self.DOOR_3_SENSOR),
            }
        except Exception as e:
            logger.error(f"Error getting pin status: {e}")
            return None
    
    def cleanup(self):
        """Cleanup GPIO and release pins"""
        try:
            # Cancel all pending timers
            for timer in self.auto_lock_timers.values():
                timer.cancel()
            self.auto_lock_timers.clear()
            
            # Cleanup GPIO
            GPIO.cleanup()
            logger.info("GPIO cleanup completed")
        except Exception as e:
            logger.error(f"Error during GPIO cleanup: {e}")
    
    def __del__(self):
        """Destructor - cleanup on deletion"""
        self.cleanup()


# Example usage and testing
if __name__ == '__main__':
    import time
    
    # Initialize controller
    controller = GPIOController()
    
    try:
        # Initialize pins
        controller.initialize_pins()
        
        # Test relay control
        print("Testing Door 1 Relay...")
        controller.unlock_door(controller.DOOR_1_RELAY)
        time.sleep(2)
        controller.lock_door(controller.DOOR_1_RELAY)
        
        # Test sensor reading
        print("\nTesting Door 1 Sensor...")
        for i in range(5):
            sensor_state = controller.read_pin(controller.DOOR_1_SENSOR)
            print(f"Door 1 Sensor: {sensor_state}")
            time.sleep(1)
        
        # Test auto-lock
        print("\nTesting Auto-lock...")
        controller.unlock_door(controller.DOOR_1_RELAY)
        controller.schedule_auto_lock(controller.DOOR_1_RELAY, delay=5)
        time.sleep(7)
        
        # Get all pins status
        print("\nAll Pins Status:")
        print(controller.get_all_pins_status())
        
    finally:
        controller.cleanup()
