# Use the computer's own trusted certificates for secure (https) connections. Python from python.org on a
# Mac ships without them, so job searches and link reading failed with CERTIFICATE_VERIFY_FAILED.
import truststore

truststore.inject_into_ssl()
