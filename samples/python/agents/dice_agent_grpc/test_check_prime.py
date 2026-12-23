"""Offline tests for the dice agent's prime checker."""

import unittest

from dice_agent_grpc.agent import check_prime


class CheckPrimeTest(unittest.TestCase):
    """Exercise the tool without starting the agent."""

    def test_odd_composites(self) -> None:
        """Check factors beyond two, including the square root."""
        self.assertEqual(check_prime([9, 15, 21, 25]), 'No prime numbers found.')

    def test_mixed_rolls(self) -> None:
        """Keep primes, ignoring repeated values and composite rolls."""
        self.assertEqual(check_prime([1, 4, 7, 9, 7]), '7 are prime numbers.')
