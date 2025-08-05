"""Excel export functionality for wool data."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, cast

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.worksheet import Worksheet

from wool_scraper.config.settings import DEFAULT_EXPORT_CONFIG, ExportConfig
from wool_scraper.models.wool_data import ScrapingResult, WoolData


class ExcelExporter:
    """Excel exporter for wool data using openpyxl and pandas.

    This class handles exporting scraped wool data to Excel format with
    proper formatting, column headers, and optional metadata inclusion.
    """

    def __init__(self, config: Optional[ExportConfig] = None) -> None:
        """Initialize the Excel exporter.

        Args:
            config: Export configuration. Uses default if not provided.
        """
        self.config = config or DEFAULT_EXPORT_CONFIG
        self.logger = logging.getLogger(__name__)

    def export_wool_data(
        self,
        wool_data: list[WoolData],
        filename: Optional[str] = None,
        include_metadata: Optional[bool] = None,
        sheet_name: Optional[str] = None,
    ) -> str:
        """Export wool data to Excel file.

        Args:
            wool_data: List of WoolData objects to export
            filename: Optional filename override
            include_metadata: Optional metadata inclusion override
            sheet_name: Optional sheet name override

        Returns:
            str: Path to the created Excel file

        Raises:
            ValueError: If wool_data is empty
            IOError: If file cannot be written
        """
        if not wool_data:
            # Create empty Excel file with headers only
            self.logger.warning("Exporting empty wool data list - creating file with headers only")
            return self._create_empty_excel_file(filename, sheet_name)

        # Use provided parameters or fall back to config
        output_filename = self._generate_filename(filename)
        include_meta = (
            include_metadata
            if include_metadata is not None
            else self.config.include_metadata
        )
        data_sheet_name = sheet_name or self.config.sheet_name

        # Ensure output directory exists
        output_path = Path(self.config.output_directory) / output_filename
        output_path.parent.mkdir(parents=True, exist_ok=True)

        self.logger.info(f"Exporting {len(wool_data)} wool items to {output_path}")

        try:
            # Convert wool data to DataFrame
            df = self._create_dataframe(wool_data)

            # Create Excel workbook with formatting
            workbook = self._create_formatted_workbook(
                df, include_meta, wool_data, data_sheet_name
            )

            # Save the workbook (overwrites if exists)
            workbook.save(output_path)

            self.logger.info(f"Successfully exported wool data to {output_path}")
            return str(output_path)

        except Exception as e:
            self.logger.error(f"Failed to export wool data to Excel: {e}")
            raise OSError(f"Failed to write Excel file: {e}") from e

    def export_scraping_result(
        self,
        result: ScrapingResult,
        filename: Optional[str] = None,
        sheet_name: Optional[str] = None,
    ) -> str:
        """Export scraping result to Excel with additional metadata.

        Args:
            result: ScrapingResult containing wool data and metadata
            filename: Optional filename override
            sheet_name: Optional sheet name override

        Returns:
            str: Path to the created Excel file
        """
        if not result.successful_items:
            self.logger.warning("No successful items to export")
            # Create empty file with metadata only
            return self._create_empty_export(result, filename, sheet_name)

        # Generate filename with timestamp if configured
        output_filename = self._generate_filename(
            filename, include_scraper_info=True, scraper_name=result.scraper_name
        )

        return self.export_wool_data(
            result.successful_items,
            output_filename,
            include_metadata=True,
            sheet_name=sheet_name,
        )

    def _create_empty_excel_file(self, filename: Optional[str] = None, sheet_name: Optional[str] = None) -> str:
        """Create an empty Excel file with headers only.
        
        Args:
            filename: Optional filename override
            sheet_name: Optional sheet name override
            
        Returns:
            str: Path to the created Excel file
        """
        output_filename = self._generate_filename(filename)
        data_sheet_name = sheet_name or self.config.sheet_name

        # Ensure output directory exists
        output_path = Path(self.config.output_directory) / output_filename
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Create empty DataFrame with just headers
        columns = {
            "brand": "Brand",
            "name": "Wool Name",
            "price": f"Price ({self.config.currency_symbol})",
            "availability": "Availability",
            "needle_size": "Needle Size",
            "composition": "Composition",
            "source_url": "Source URL" if self.config.include_source_info else None,
            "scraped_at": "Scraped At" if self.config.include_timestamps else None,
        }

        # Remove None columns
        columns = {k: v for k, v in columns.items() if v is not None}

        # Create empty DataFrame with column headers
        df = pd.DataFrame(columns=list(columns.values()))

        # Create and save workbook
        workbook = self._create_formatted_workbook(df, False, [], data_sheet_name)
        workbook.save(output_path)

        self.logger.info(f"Created empty Excel file at {output_path}")
        return str(output_path)

    def _create_dataframe(self, wool_data: list[WoolData]) -> pd.DataFrame:
        """Convert wool data to pandas DataFrame.

        Args:
            wool_data: List of WoolData objects

        Returns:
            pd.DataFrame: Formatted DataFrame ready for Excel export
        """
        # Define column order and headers
        columns = {
            "brand": "Brand",
            "name": "Wool Name",
            "price": f"Price ({self.config.currency_symbol})",
            "availability": "Availability",
            "needle_size": "Needle Size",
            "composition": "Composition",
            "source_url": "Source URL" if self.config.include_source_info else None,
            "scraped_at": "Scraped At" if self.config.include_timestamps else None,
        }

        # Remove None columns
        columns = {k: v for k, v in columns.items() if v is not None}

        # Convert to list of dictionaries
        data_dicts = []
        for wool in wool_data:
            data_dict = {
                "brand": wool.brand,
                "name": wool.name,
                "price": wool.price,
                "availability": wool.availability,
                "needle_size": wool.needle_size,
                "composition": wool.composition,
            }

            # Add optional fields based on configuration
            if self.config.include_source_info:
                data_dict["source_url"] = wool.source_url

            if self.config.include_timestamps:
                data_dict["scraped_at"] = (
                    wool.scraped_at.strftime("%Y-%m-%d %H:%M:%S")
                    if wool.scraped_at
                    else None
                )

            data_dicts.append(data_dict)

        # Create DataFrame with proper column names
        df = pd.DataFrame(data_dicts)
        df = df.rename(columns=columns)

        # Reorder columns
        column_order = list(columns.values())
        df = df[column_order]

        return df

    def _create_formatted_workbook(
        self,
        df: pd.DataFrame,
        include_metadata: bool,
        wool_data: list[WoolData],
        sheet_name: Optional[str] = None,
    ) -> Workbook:
        """Create formatted Excel workbook.

        Args:
            df: DataFrame containing wool data
            include_metadata: Whether to include metadata sheet
            wool_data: Original wool data for metadata calculation
            sheet_name: Optional override for sheet name

        Returns:
            Workbook: Formatted Excel workbook
        """
        workbook = Workbook()

        # Remove default sheet and create data sheet
        workbook.remove(workbook.active)
        data_sheet_name = sheet_name or self.config.sheet_name
        data_sheet = workbook.create_sheet(title=data_sheet_name)

        # Add DataFrame to worksheet
        for row in dataframe_to_rows(df, index=False, header=True):
            data_sheet.append(row)

        # Format the data sheet
        self._format_data_sheet(data_sheet, len(df))

        # Add metadata sheet if requested
        if include_metadata:
            self._add_metadata_sheet(workbook, wool_data)

        return workbook

    def _format_data_sheet(self, worksheet: Worksheet, data_rows: int) -> None:
        """Apply formatting to the data sheet.

        Args:
            worksheet: Excel worksheet to format
            data_rows: Number of data rows (excluding header)
        """
        # Header formatting
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(
            start_color="366092", end_color="366092", fill_type="solid"
        )
        header_alignment = Alignment(horizontal="center", vertical="center")

        # Format header row
        for cell in worksheet[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        # Auto-adjust column widths if configured
        if self.config.auto_adjust_columns:
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter

                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except Exception:
                        pass

                # Set minimum width of 10, maximum of 50
                adjusted_width = min(max(max_length + 2, 10), 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width

        # Format price column as currency if it exists
        price_column = None
        price_header = f"Price ({self.config.currency_symbol})"
        for _idx, cell in enumerate(worksheet[1], 1):
            if cell.value == price_header:
                price_column = cell.column_letter
                break

        if price_column and data_rows > 0:
            currency_format = f"{self.config.currency_symbol}#,##0.00"
            for row in range(
                2, data_rows + 2
            ):  # +2 because of header and 1-based indexing
                cell = worksheet[f"{price_column}{row}"]
                if cell.value is not None:
                    cell.number_format = currency_format

    def _add_metadata_sheet(
        self, workbook: Workbook, wool_data: list[WoolData]
    ) -> None:
        """Add metadata sheet to workbook.

        Args:
            workbook: Excel workbook to add metadata to
            wool_data: Wool data for metadata calculation
        """
        metadata_sheet = workbook.create_sheet(title=self.config.metadata_sheet_name)

        # Calculate comprehensive metadata
        metadata = self._calculate_metadata(wool_data)

        # Add metadata to sheet
        for row_idx, row_data in enumerate(metadata, 1):
            key, value = row_data
            metadata_sheet.cell(row=row_idx, column=1, value=key)
            metadata_sheet.cell(row=row_idx, column=2, value=value)

        # Format metadata sheet
        self._format_metadata_sheet(metadata_sheet)

    def _format_metadata_sheet(self, worksheet: Worksheet) -> None:
        """Format the metadata sheet.

        Args:
            worksheet: Metadata worksheet to format
        """
        # Header formatting for section headers
        header_font = Font(bold=True, color="366092")

        # Format section headers (rows with empty second column)
        for row in worksheet.iter_rows():
            if row[0].value and not row[1].value and row[0].value != "":
                row[0].font = header_font

        # Auto-adjust column widths
        worksheet.column_dimensions["A"].width = 20
        worksheet.column_dimensions["B"].width = 25

    def _create_empty_export(
        self,
        result: ScrapingResult,
        filename: Optional[str] = None,
        sheet_name: Optional[str] = None,
    ) -> str:
        """Create empty Excel file with metadata when no data is available.

        Args:
            result: ScrapingResult with no successful items
            filename: Optional filename override

        Returns:
            str: Path to created file
        """
        output_filename = filename or self.config.output_filename
        output_path = Path(self.config.output_directory) / output_filename
        output_path.parent.mkdir(parents=True, exist_ok=True)

        workbook = Workbook()
        workbook.remove(workbook.active)

        # Create empty data sheet
        data_sheet_name = sheet_name or self.config.sheet_name
        data_sheet = workbook.create_sheet(title=data_sheet_name)
        data_sheet.append(
            [
                "Brand",
                "Wool Name",
                "Price (€)",
                "Availability",
                "Needle Size",
                "Composition",
                "Source URL",
                "Scraped At",
            ]
        )
        data_sheet.append(["No data available", "", "", "", "", "", "", ""])

        # Add metadata sheet with error information
        metadata_sheet = workbook.create_sheet(title=self.config.metadata_sheet_name)
        export_time = datetime.now()

        metadata = [
            ["Export Information", ""],
            ["Export Date", export_time.strftime("%Y-%m-%d %H:%M:%S")],
            ["Total Items Processed", result.total_processed],
            ["Successful Items", len(result.successful_items)],
            ["Failed Items", len(result.failed_items)],
            ["Execution Time", f"{result.execution_time:.2f}s"],
            ["", ""],
            ["Errors", ""],
        ]

        # Add errors
        for error in result.errors[:10]:  # Limit to first 10 errors
            metadata.append(["", error])

        for row_idx, row_data in enumerate(metadata, 1):
            row_list = cast(list[str], row_data)
            key: str = row_list[0]
            value: str = row_list[1]
            metadata_sheet.cell(row=row_idx, column=1, value=key)
            metadata_sheet.cell(row=row_idx, column=2, value=value)

        self._format_metadata_sheet(metadata_sheet)

        workbook.save(output_path)
        self.logger.info(f"Created empty export file with metadata at {output_path}")

        return str(output_path)

    def _generate_filename(
        self,
        filename: Optional[str] = None,
        include_scraper_info: bool = False,
        scraper_name: Optional[str] = None,
    ) -> str:
        """Generate filename with optional timestamp and scraper info.

        Args:
            filename: Optional filename override
            include_scraper_info: Whether to include scraper name in filename
            scraper_name: Name of the scraper for filename generation

        Returns:
            str: Generated filename
        """
        if filename:
            return filename

        base_name = Path(self.config.output_filename).stem
        extension = Path(self.config.output_filename).suffix

        # Add timestamp if configured
        if self.config.include_timestamps:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_name = f"{base_name}_{timestamp}"

        # Add scraper info if requested
        if include_scraper_info and scraper_name:
            base_name = f"{base_name}_{scraper_name.lower().replace(' ', '_')}"

        return f"{base_name}{extension}"

    def _calculate_metadata(self, wool_data: list[WoolData]) -> list[list[str]]:
        """Calculate comprehensive metadata for the export.

        Args:
            wool_data: List of wool data for calculation

        Returns:
            List of metadata rows as [key, value] pairs
        """
        export_time = datetime.now()
        total_items = len(wool_data)

        # Basic statistics
        items_with_price = sum(1 for wool in wool_data if wool.price is not None)
        items_in_stock = sum(
            1
            for wool in wool_data
            if wool.availability and "stock" in wool.availability.lower()
        )
        items_with_composition = sum(1 for wool in wool_data if wool.composition)
        items_with_needle_size = sum(1 for wool in wool_data if wool.needle_size)

        # Unique counts
        unique_brands = len({wool.brand for wool in wool_data})
        unique_sources = len({wool.source_url for wool in wool_data if wool.source_url})

        # Price statistics
        prices = [wool.price for wool in wool_data if wool.price is not None]
        avg_price = sum(prices) / len(prices) if prices else 0
        min_price = min(prices) if prices else 0
        max_price = max(prices) if prices else 0

        # Build metadata structure
        metadata = [
            ["Export Information", ""],
            ["Export Date", export_time.strftime("%Y-%m-%d %H:%M:%S")],
            ["Configuration", ""],
            ["Include Timestamps", str(self.config.include_timestamps)],
            ["Include Source Info", str(self.config.include_source_info)],
            ["Currency Symbol", self.config.currency_symbol],
            ["", ""],
            ["Data Summary", ""],
            ["Total Items", str(total_items)],
            ["Unique Brands", str(unique_brands)],
        ]

        # Add source info if configured
        if self.config.include_source_info:
            metadata.append(["Unique Sources", str(unique_sources)])

        metadata.extend(
            [
                ["", ""],
                ["Data Completeness", ""],
                [
                    "Items with Price",
                    f"{items_with_price} ({(items_with_price / total_items * 100):.1f}%)"
                    if total_items > 0
                    else "0",
                ],
                [
                    "Items in Stock",
                    f"{items_in_stock} ({(items_in_stock / total_items * 100):.1f}%)"
                    if total_items > 0
                    else "0",
                ],
                [
                    "Items with Composition",
                    f"{items_with_composition} ({(items_with_composition / total_items * 100):.1f}%)"
                    if total_items > 0
                    else "0",
                ],
                [
                    "Items with Needle Size",
                    f"{items_with_needle_size} ({(items_with_needle_size / total_items * 100):.1f}%)"
                    if total_items > 0
                    else "0",
                ],
            ]
        )

        # Add price statistics if configured to include statistics
        if self.config.include_statistics and prices:
            metadata.extend(
                [
                    ["", ""],
                    ["Price Statistics", ""],
                    ["Average Price", f"{self.config.currency_symbol}{avg_price:.2f}"],
                    ["Minimum Price", f"{self.config.currency_symbol}{min_price:.2f}"],
                    ["Maximum Price", f"{self.config.currency_symbol}{max_price:.2f}"],
                    [
                        "Price Range",
                        f"{self.config.currency_symbol}{max_price - min_price:.2f}",
                    ],
                ]
            )

        return metadata
