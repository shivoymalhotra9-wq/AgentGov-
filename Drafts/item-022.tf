resource "oci_core_vcn" "test_vcn" {
  cidr_block = "10.0.0.0/16"
  compartment_id = "ocid1.test.com"
  display_name = "test-vcn"
  dns_label = "test-vcn"
}
resource "oci_core_subnet" "test_subnet" {
  cidr_block = "10.0.1.0/24"
  compartment_id = "ocid1.test.com"
  vcn_id = oci_core_vcn.test_vcn.id
  display_name = "test-subnet"
  dns_label = "test-subnet"
  prohibit_public_ip_on_vnic = true
  prohibit_internet_ingress = true
}
