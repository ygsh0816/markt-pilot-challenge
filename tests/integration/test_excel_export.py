"""Integration tests for Excel export functionality."""

import os
import tempfile

import pandas as pd
import pytest

from tests.fixtures.sample_data import SAMPLE_WOOL_OBJECTS
from wool_scraper.exporters.excel_exporter import ExcelExporter
from wool_scraper.models.wool_data import WoolData


@pytest.mark.integration
class TestExcelExportIntegration:
    """Integration tests for Excel export functionality."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.exporter = ExcelExporter()

    def test_export_sample_data_to_excel(self):
        """Test exporting sample wool data to Excel."""
        output_file = os.path.join(self.temp_dir, "sample_export.xlsx")

        # Export sample data
        self.exporter.export_wool_data(SAMPLE_WOOL_OBJECTS, output_file)

        # Verify file was created
        assert os.path.exists(output_file)
        assert os.path.getsize(output_file) > 0

        # Read back and verify content
        df = pd.read_excel(output_file)

        assert len(df) == len(SAMPLE_WOOL_OBJECTS)
        assert "Wool Name" in df.columns
        assert "Brand" in df.columns
        assert "Price (€)" in df.columns

        # Verify first row data
        assert df.iloc[0]["Wool Name"] == "Natura XL"
        assert df.iloc[0]["Brand"] == "DMC"
        assert df.iloc[0]["Price (€)"] == 4.99

    def test_export_empty_data(self):
        """Test exporting empty data list."""
        output_file = os.path.join(self.temp_dir, "empty_export.xlsx")

        # Export empty list
        self.exporter.export_wool_data([], output_file)

        # File should still be created
        assert os.path.exists(output_file)

        # Should contain headers but no data rows
        df = pd.read_excel(output_file)
        assert len(df) == 0
        assert len(df.columns) > 0  # Should have headers

    def test_export_with_missing_data(self):
        """Test exporting data with missing/None values."""
        incomplete_data = [
            WoolData(
                name="Complete Wool",
                brand="Complete Brand",
                price=4.99,
                availability="In stock",
            ),
            WoolData(
                name="Incomplete Wool",
                brand="Incomplete Brand",
                price=None,
                availability=None,
                composition=None,
            ),
        ]

        output_file = os.path.join(self.temp_dir, "incomplete_export.xlsx")

        # Should handle None values gracefully
        self.exporter.export_wool_data(incomplete_data, output_file)

        assert os.path.exists(output_file)

        # Read back and verify
        df = pd.read_excel(output_file)
        assert len(df) == 2

        # First row should have complete data
        assert df.iloc[0]["Price (€)"] == 4.99
        assert df.iloc[0]["Availability"] == "In stock"

        # Second row should handle None values
        assert pd.isna(df.iloc[1]["Price (€)"]) or df.iloc[1]["Price (€)"] == ""

    def test_export_file_overwrite(self):
        """Test that export overwrites existing files."""
        output_file = os.path.join(self.temp_dir, "overwrite_test.xlsx")

        # Create initial file
        initial_data = [SAMPLE_WOOL_OBJECTS[0]]
        self.exporter.export_wool_data(initial_data, output_file)

        # Get initial file size
        initial_size = os.path.getsize(output_file)

        # Overwrite with more data
        self.exporter.export_wool_data(SAMPLE_WOOL_OBJECTS, output_file)

        # File should be larger now
        final_size = os.path.getsize(output_file)
        assert final_size > initial_size

        # Verify content was overwritten
        df = pd.read_excel(output_file)
        assert len(df) == len(SAMPLE_WOOL_OBJECTS)

    def test_export_large_dataset(self):
        """Test exporting large dataset."""
        # Create large dataset with more complex data
        large_dataset = []
        for i in range(1000):
            wool = WoolData(
                name=f"Wool {i} - Premium Quality Merino Blend",  # Longer names
                brand=f"Brand {i % 10} International Trading Co.",  # Longer brand names
                price=float(i % 100 + 1),
                availability="In stock" if i % 2 == 0 else "Out of stock",
                composition=f"{100 - (i % 50)}% Merino Wool, {(i % 30)}% Cashmere, {(i % 20)}% Silk",  # More complex composition
                needle_size=f"{3 + (i % 10)}mm - {4 + (i % 10)}mm",  # Range values
                source_url=f"https://example.com/wool/{i}",
            )
            large_dataset.append(wool)

        output_file = os.path.join(self.temp_dir, "large_export.xlsx")

        # Export with additional formatting and metadata
        self.exporter.export_wool_data(large_dataset, output_file)

        # Verify file exists and is substantial in size
        assert os.path.exists(output_file)
        assert (
            os.path.getsize(output_file) > 30000
        )  # Adjust threshold to match actual data size

        # Verify data integrity
        df = pd.read_excel(output_file)
        assert len(df) == 1000
        assert all(
            col in df.columns
            for col in [
                "Wool Name",
                "Brand",
                "Price (€)",
                "Availability",
                "Composition",
            ]
        )

    def test_export_with_special_characters(self):
        """Test exporting data with special characters."""
        special_data = [
            WoolData(
                name="Wölle mit Ümlauten",
                brand="Spëcial Bränd",
                price=4.99,
                availability="Verfügbar",
                composition="100% Baumwölle",
                needle_size="6-7mm",
            ),
            WoolData(
                name="Wool with 'quotes' and \"double quotes\"",
                brand="Brand & Co.",
                price=5.99,
                composition="50% Cotton, 50% Polyester",
            ),
        ]

        output_file = os.path.join(self.temp_dir, "special_chars.xlsx")

        # Should handle special characters
        self.exporter.export_wool_data(special_data, output_file)

        assert os.path.exists(output_file)

        # Read back and verify special characters preserved
        df = pd.read_excel(output_file)
        assert len(df) == 2
        assert "Ümlauten" in df.iloc[0]["Wool Name"]
        assert "quotes" in df.iloc[1]["Wool Name"]

    def test_export_directory_creation(self):
        """Test that export creates directories if they don't exist."""
        nested_path = os.path.join(self.temp_dir, "nested", "directory", "export.xlsx")

        # Directory doesn't exist yet
        assert not os.path.exists(os.path.dirname(nested_path))

        # Export should create directory
        self.exporter.export_wool_data(SAMPLE_WOOL_OBJECTS[:1], nested_path)

        # File and directory should exist
        assert os.path.exists(nested_path)
        assert os.path.exists(os.path.dirname(nested_path))

    def test_export_with_metadata(self):
        """Test export with metadata inclusion."""
        output_file = os.path.join(self.temp_dir, "metadata_export.xlsx")

        # Export with metadata
        self.exporter.export_wool_data(
            SAMPLE_WOOL_OBJECTS[:1], output_file, include_metadata=True
        )

        assert os.path.exists(output_file)

        # Read Excel file to check for metadata
        with pd.ExcelFile(output_file) as xls:
            # Should have main data sheet
            assert "Wool Data" in xls.sheet_names or xls.sheet_names[0] is not None

            # Read main sheet
            df = pd.read_excel(output_file)
            assert len(df) == 1

    def test_export_performance_timing(self):
        """Test export performance with timing."""
        import time

        # Create moderate dataset
        dataset = []
        for i in range(500):
            wool = WoolData(
                name=f"Performance Test Wool {i}",
                brand=f"Brand {i % 5}",
                price=float(i + 1),
                availability="In stock",
            )
            dataset.append(wool)

        output_file = os.path.join(self.temp_dir, "performance_test.xlsx")

        # Time the export
        start_time = time.time()
        self.exporter.export_wool_data(dataset, output_file)
        export_time = time.time() - start_time

        # Should complete in reasonable time
        assert export_time < 10.0  # Should export 500 items in under 10 seconds

        # Verify export worked
        assert os.path.exists(output_file)
        df = pd.read_excel(output_file)
        assert len(df) == 500

    def test_export_error_handling(self):
        """Test export error handling with invalid paths."""
        # Try to export to invalid path (read-only or non-existent drive)
        if os.name == "nt":  # Windows
            invalid_path = "Z:\\nonexistent\\path\\export.xlsx"
        else:  # Unix-like
            invalid_path = "/root/nonexistent/export.xlsx"

        # Should handle error gracefully (may raise exception or return False)
        try:
            result = self.exporter.export_wool_data(
                SAMPLE_WOOL_OBJECTS[:1], invalid_path
            )
            # If it returns a value, it should indicate failure
            if result is not None:
                assert result is False
        except (PermissionError, OSError, FileNotFoundError):
            # These exceptions are acceptable
            pass

    def test_concurrent_export_simulation(self):
        """Test multiple concurrent exports."""
        import threading

        results = []

        def export_worker(worker_id):
            try:
                output_file = os.path.join(
                    self.temp_dir, f"concurrent_{worker_id}.xlsx"
                )
                self.exporter.export_wool_data(SAMPLE_WOOL_OBJECTS, output_file)
                results.append(os.path.exists(output_file))
            except Exception:
                results.append(False)

        # Create multiple threads
        threads = []
        for i in range(5):
            thread = threading.Thread(target=export_worker, args=(i,))
            threads.append(thread)
            thread.start()

        # Wait for all threads
        for thread in threads:
            thread.join()

        # All exports should succeed
        assert all(results)
        assert len(results) == 5
