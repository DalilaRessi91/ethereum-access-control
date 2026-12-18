// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/proxy/utils/Initializable.sol";

contract OwnableBase is Initializable {
    address public owner;

    function __OwnableBase_init(address owner_) internal onlyInitializing {
        owner = owner_;
    }

    modifier onlyOwner() {
        require(msg.sender == owner, "not owner");
        _;
    }
}

contract Vault is OwnableBase {
    uint256 public cap;

    function initialize(address owner_, uint256 cap_) external initializer {
        __OwnableBase_init(owner_);
        cap = cap_;
    }

    receive() external payable {}

    function withdraw(address payable to) external onlyOwner {
        to.transfer(address(this).balance);
    }
}
