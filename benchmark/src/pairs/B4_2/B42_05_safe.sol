// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

// Logic contract, initialized through the proxy. Initializable keeps its flags in slot 0.
contract Initializable {
    bool private initialized;
    bool private initializing;
    uint256[49] private __gap;

    modifier initializer() {
        require(initializing || !initialized, "already initialized");
        bool isTopLevelCall = !initializing;
        if (isTopLevelCall) {
            initializing = true;
            initialized = true;
        }
        _;
        if (isTopLevelCall) {
            initializing = false;
        }
    }
}

contract Governance is Initializable {
    address public guardian;

    function initialize(address guardian_) external initializer {
        guardian = guardian_;
    }

    function withdraw(address payable to, uint256 amount) external {
        require(msg.sender == guardian);
        to.transfer(amount);
    }
}

contract UpgradeabilityProxy {
    bytes32 internal constant IMPLEMENTATION_SLOT = bytes32(uint256(keccak256("eip1967.proxy.implementation")) - 1);

    function _implementation() internal view returns (address impl) {
        bytes32 slot = IMPLEMENTATION_SLOT;
        assembly { impl := sload(slot) }
    }

    function _setImplementation(address impl) internal {
        bytes32 slot = IMPLEMENTATION_SLOT;
        assembly { sstore(slot, impl) }
    }

    receive() external payable {}

    fallback() external payable {
        address impl = _implementation();
        assembly {
            calldatacopy(0, 0, calldatasize())
            let result := delegatecall(gas(), impl, 0, calldatasize(), 0, 0)
            returndatacopy(0, 0, returndatasize())
            switch result
            case 0 { revert(0, returndatasize()) }
            default { return(0, returndatasize()) }
        }
    }
}

contract AdminProxy is UpgradeabilityProxy {
    bytes32 internal constant ADMIN_SLOT = bytes32(uint256(keccak256("eip1967.proxy.admin")) - 1);

    function _proxyAdmin() internal view returns (address admin) {
        bytes32 slot = ADMIN_SLOT;
        assembly { admin := sload(slot) }
    }

    constructor(address impl, address admin, bytes memory initData) payable {
        _setImplementation(impl);
        (bool ok, ) = impl.delegatecall(initData);
        require(ok);
        bytes32 slot = ADMIN_SLOT;
        assembly { sstore(slot, admin) }
    }

    function upgradeTo(address impl) external {
        require(msg.sender == _proxyAdmin());
        _setImplementation(impl);
    }
}
