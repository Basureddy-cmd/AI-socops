"""
Unit tests for time window management in correlation engine
Tests Requirements 1.3, 1.6-1.14
"""
import unittest
from unittest.mock import Mock, patch, MagicMock
from correlation_engine import CorrelationEngine
import psycopg2


class TestTimeWindowManagement(unittest.TestCase):
    """Test time window configuration and management"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Mock database connection to avoid actual DB calls
        self.mock_conn = MagicMock()
        self.mock_cursor = MagicMock()
        self.mock_conn.cursor.return_value.__enter__.return_value = self.mock_cursor
        
    @patch('correlation_engine.psycopg2.connect')
    def test_default_time_windows_loaded(self, mock_connect):
        """Test that default time windows are available"""
        mock_connect.return_value = self.mock_conn
        
        # Mock database returning default time windows
        self.mock_cursor.fetchall.return_value = [
            {'attack_type': 'ssh_brute_force', 'time_window_seconds': 600},
            {'attack_type': 'web_attack', 'time_window_seconds': 300},
            {'attack_type': 'windows_auth_failure', 'time_window_seconds': 600},
            {'attack_type': 'privilege_escalation', 'time_window_seconds': 900},
            {'attack_type': 'malware_detection', 'time_window_seconds': 3600},
            {'attack_type': 'file_integrity', 'time_window_seconds': 1800},
            {'attack_type': 'vulnerability_exploit', 'time_window_seconds': 1200}
        ]
        
        engine = CorrelationEngine()
        
        # Verify default time windows
        self.assertEqual(engine._get_time_window('ssh_brute_force'), 600)  # 10 minutes
        self.assertEqual(engine._get_time_window('web_attack'), 300)  # 5 minutes
        self.assertEqual(engine._get_time_window('windows_auth_failure'), 600)  # 10 minutes
        self.assertEqual(engine._get_time_window('privilege_escalation'), 900)  # 15 minutes
        self.assertEqual(engine._get_time_window('malware_detection'), 3600)  # 60 minutes
        self.assertEqual(engine._get_time_window('file_integrity'), 1800)  # 30 minutes
        self.assertEqual(engine._get_time_window('vulnerability_exploit'), 1200)  # 20 minutes
    
    @patch('correlation_engine.psycopg2.connect')
    def test_configure_time_window_updates_database(self, mock_connect):
        """Test that configuring time window updates database"""
        mock_connect.return_value = self.mock_conn
        self.mock_cursor.fetchall.return_value = []
        
        engine = CorrelationEngine()
        
        # Configure new time window
        engine.configure_time_window('ssh_brute_force', 1200)
        
        # Verify database was updated
        self.mock_cursor.execute.assert_called()
        call_args = self.mock_cursor.execute.call_args_list
        
        # Check that INSERT/UPDATE was called with correct values
        insert_call = [call for call in call_args if 'INSERT INTO correlation_time_windows' in str(call)]
        self.assertTrue(len(insert_call) > 0, "Database INSERT should be called")
        
        # Verify commit was called
        self.mock_conn.commit.assert_called()
    
    @patch('correlation_engine.psycopg2.connect')
    def test_configure_time_window_updates_cache(self, mock_connect):
        """Test that configuring time window updates in-memory cache"""
        mock_connect.return_value = self.mock_conn
        self.mock_cursor.fetchall.return_value = []
        
        engine = CorrelationEngine()
        
        # Configure new time window
        engine.configure_time_window('ssh_brute_force', 1200)
        
        # Verify cache is updated
        self.assertEqual(engine._time_window_cache['ssh_brute_force'], 1200)
    
    @patch('correlation_engine.psycopg2.connect')
    def test_get_time_window_config_returns_all_windows(self, mock_connect):
        """Test that get_time_window_config returns all configured windows"""
        mock_connect.return_value = self.mock_conn
        
        # Mock database returning time windows
        self.mock_cursor.fetchall.return_value = [
            {'attack_type': 'ssh_brute_force', 'time_window_seconds': 600},
            {'attack_type': 'web_attack', 'time_window_seconds': 300},
            {'attack_type': 'custom_attack', 'time_window_seconds': 1500}
        ]
        
        engine = CorrelationEngine()
        config = engine.get_time_window_config()
        
        # Verify all attack types are present
        self.assertIn('ssh_brute_force', config)
        self.assertIn('web_attack', config)
        self.assertIn('custom_attack', config)
        
        # Verify values
        self.assertEqual(config['ssh_brute_force'], 600)
        self.assertEqual(config['web_attack'], 300)
        self.assertEqual(config['custom_attack'], 1500)
    
    @patch('correlation_engine.psycopg2.connect')
    def test_time_window_validation(self, mock_connect):
        """Test that time window validation rejects invalid values"""
        mock_connect.return_value = self.mock_conn
        self.mock_cursor.fetchall.return_value = []
        
        engine = CorrelationEngine()
        
        # Test negative value
        with self.assertRaises(ValueError):
            engine.configure_time_window('ssh_brute_force', -100)
        
        # Test zero value
        with self.assertRaises(ValueError):
            engine.configure_time_window('ssh_brute_force', 0)
    
    @patch('correlation_engine.psycopg2.connect')
    def test_fallback_to_defaults_on_db_failure(self, mock_connect):
        """Test that engine falls back to defaults if database is unavailable"""
        # Simulate database connection failure
        mock_connect.return_value = None
        
        engine = CorrelationEngine()
        
        # Should still return default values
        self.assertEqual(engine._get_time_window('ssh_brute_force'), 600)
        self.assertEqual(engine._get_time_window('web_attack'), 300)
    
    @patch('correlation_engine.psycopg2.connect')
    def test_cache_ttl_refresh(self, mock_connect):
        """Test that cache is refreshed after TTL expires"""
        mock_connect.return_value = self.mock_conn
        
        # First load
        self.mock_cursor.fetchall.return_value = [
            {'attack_type': 'ssh_brute_force', 'time_window_seconds': 600}
        ]
        
        engine = CorrelationEngine()
        self.assertEqual(engine._get_time_window('ssh_brute_force'), 600)
        
        # Simulate cache expiration
        from datetime import datetime, timedelta
        engine._cache_timestamp = datetime.utcnow() - timedelta(seconds=400)
        
        # Update database value
        self.mock_cursor.fetchall.return_value = [
            {'attack_type': 'ssh_brute_force', 'time_window_seconds': 1200}
        ]
        
        # Should reload from database
        self.assertEqual(engine._get_time_window('ssh_brute_force'), 1200)
    
    @patch('correlation_engine.psycopg2.connect')
    def test_runtime_configuration_updates(self, mock_connect):
        """Test that runtime configuration updates work correctly"""
        mock_connect.return_value = self.mock_conn
        self.mock_cursor.fetchall.return_value = []
        
        engine = CorrelationEngine()
        
        # Initial value (default)
        initial_window = engine._get_time_window('ssh_brute_force')
        self.assertEqual(initial_window, 600)
        
        # Update at runtime
        engine.configure_time_window('ssh_brute_force', 900)
        
        # Verify updated value is used
        updated_window = engine._get_time_window('ssh_brute_force')
        self.assertEqual(updated_window, 900)
    
    @patch('correlation_engine.psycopg2.connect')
    def test_custom_attack_type_time_window(self, mock_connect):
        """Test that custom attack types can have time windows configured"""
        mock_connect.return_value = self.mock_conn
        self.mock_cursor.fetchall.return_value = []
        
        engine = CorrelationEngine()
        
        # Configure time window for custom attack type
        engine.configure_time_window('custom_ddos_attack', 7200)
        
        # Verify it's stored and retrievable
        self.assertEqual(engine._get_time_window('custom_ddos_attack'), 7200)
    
    @patch('correlation_engine.psycopg2.connect')
    def test_database_persistence(self, mock_connect):
        """Test that time window configurations persist in database"""
        mock_connect.return_value = self.mock_conn
        self.mock_cursor.fetchall.return_value = []
        
        engine = CorrelationEngine()
        
        # Configure time window
        engine.configure_time_window('ssh_brute_force', 1800)
        
        # Verify INSERT/UPDATE with ON CONFLICT was called
        execute_calls = [str(call) for call in self.mock_cursor.execute.call_args_list]
        insert_calls = [call for call in execute_calls if 'INSERT INTO correlation_time_windows' in call]
        
        self.assertTrue(len(insert_calls) > 0, "Should insert into database")
        
        # Verify ON CONFLICT DO UPDATE is present
        on_conflict_calls = [call for call in insert_calls if 'ON CONFLICT' in call]
        self.assertTrue(len(on_conflict_calls) > 0, "Should handle conflicts with UPDATE")


class TestTimeWindowIntegration(unittest.TestCase):
    """Integration tests for time window usage in correlation"""
    
    @patch('correlation_engine.psycopg2.connect')
    def test_time_window_used_in_correlation(self, mock_connect):
        """Test that configured time windows are used during correlation"""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connect.return_value = mock_conn
        
        # Mock database with custom time window
        mock_cursor.fetchall.return_value = [
            {'attack_type': 'ssh_brute_force', 'time_window_seconds': 300}  # 5 minutes instead of 10
        ]
        
        engine = CorrelationEngine()
        
        # Create test alerts within 5 minute window (need 5 alerts to meet threshold)
        from datetime import datetime, timedelta
        base_time = datetime.utcnow()
        
        alerts = [
            {
                'attack_type': 'ssh_brute_force',
                'timestamp': base_time.isoformat(),
                'data': {'srcip': '192.168.1.100'},
                'agent': {'name': 'server1'},
                'id': 'alert1'
            },
            {
                'attack_type': 'ssh_brute_force',
                'timestamp': (base_time + timedelta(minutes=1)).isoformat(),
                'data': {'srcip': '192.168.1.100'},
                'agent': {'name': 'server1'},
                'id': 'alert2'
            },
            {
                'attack_type': 'ssh_brute_force',
                'timestamp': (base_time + timedelta(minutes=2)).isoformat(),
                'data': {'srcip': '192.168.1.100'},
                'agent': {'name': 'server1'},
                'id': 'alert3'
            },
            {
                'attack_type': 'ssh_brute_force',
                'timestamp': (base_time + timedelta(minutes=3)).isoformat(),
                'data': {'srcip': '192.168.1.100'},
                'agent': {'name': 'server1'},
                'id': 'alert4'
            },
            {
                'attack_type': 'ssh_brute_force',
                'timestamp': (base_time + timedelta(minutes=4)).isoformat(),
                'data': {'srcip': '192.168.1.100'},
                'agent': {'name': 'server1'},
                'id': 'alert5'
            }
        ]
        
        # Correlate alerts
        incidents = engine.correlate_alerts(alerts)
        
        # Should create incident because alerts are within 5 minute window and meet threshold
        self.assertEqual(len(incidents), 1, "Should create one incident")


def run_tests():
    """Run all tests"""
    unittest.main(argv=[''], verbosity=2, exit=False)


if __name__ == '__main__':
    run_tests()

