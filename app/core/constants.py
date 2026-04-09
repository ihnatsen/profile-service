# constants for redis
SOCKET_CONNECT_TIMEOUT: int = 1
SOCKET_TIMEOUT: int = 1

# constants for config
ENV_NESTED_MAX_SPLIT: int = 1

# constants for generating password
MIN_PASSWORD_LENGTH: int = 8
MAX_PASSWORD_ADDITIONAL_LENGTH: int = 13

# Constants for rate limiting to prevent abuse of temporary password resend functionality
MAX_ATTEMPTS_PER_HOUR: int = 5
MAX_ATTEMPTS_PER_DAY: int = 10
COUNTDOWN_SECONDS: int = 30 # Time in seconds to wait before allowing another resend attempt after hitting the hourly limit
